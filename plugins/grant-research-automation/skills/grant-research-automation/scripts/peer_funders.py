#!/usr/bin/env python3
"""Who already funds groups like this one, nearby? Free: IRS business master file + the public grants index at
funders.opengrants.io (built from foundations' tax returns) + the IRS e-file reader. No tool credits.

Usage: python3 -I peer_funders.py OUT_DIR --ein EIN --zip ZIP [--ntee K3,P60] [--revenue N] [--keywords "food,pantry"]
  --ntee      NTEE prefixes that define "same kind of work". Default: the organization's own NTEE (first 2 characters).
              Required when its NTEE is missing or religious (X...), since peers would then be churches.
  --revenue   the organization's yearly revenue; peers are kept between a tenth and ten times it (default: any size)
Writes OUT_DIR/peers.json and OUT_DIR/peers.md. merge_research.py reads peers.json.

What it does
1. Peers: same NTEE family, same county first, then same 3-digit ZIP area, then same state; up to 30, closest in size.
2. Funders of those peers since five years ago, from each peer's grants-index page (one free page per peer).
3. Drops pass-through money that can't be applied to: donor-advised funds, giving platforms, in-kind distributors,
   and out-of-state federations and community foundations (their gifts are donors' choices, not open programs).
4. Reads every remaining private foundation's newest IRS return (irs_return.py): preselected-only box, application
   section, website. "Closed" foundations are kept only when the return names a website (the skill's website-wins
   rule needs a look at it); otherwise they are listed in peers.md as dropped, with the reason.
Tested Dec 26, 2026 on a real Ohio food pantry with a hand-verified list (13 nearby pantries): found 4 of the 12 delivered prospects,
including the top two, plus Enterprise Holdings Foundation (applications any time; funded 3 nearby pantries), which the
delivered list did not have. Four other local family foundations it surfaced were closed per their 2025 returns.
Exit 2 with "DATA SOURCE UNREACHABLE" if a site can't be reached, so an outage is never reported as "no funders found".
"""
import collections, csv, http.client, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.expanduser("~/.grant_finder_cache")
os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (grant research; public data)"}
NOW = time.gmtime().tm_year


def opt(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


out_dir = sys.argv[1]
os.makedirs(out_dir, exist_ok=True)
EIN = re.sub(r"\D", "", opt("--ein", "")).zfill(9)
ZIP = (opt("--zip", "") or "")[:5]
REV = float(opt("--revenue", 0) or 0)
KW = [k.strip().lower() for k in (opt("--keywords", "") or "").split(",") if k.strip()]


def unreachable(url, why):
    print(f"DATA SOURCE UNREACHABLE: {url} ({why}). Skip the peer-funder leads and say so in status.md.", file=sys.stderr)
    sys.exit(2)


def fetch(url, name, max_age_days=30):
    p = os.path.join(CACHE, name)
    if not os.path.exists(p) or time.time() - os.path.getmtime(p) > max_age_days * 86400:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
                tmp = f"{p}.{os.getpid()}.tmp"; open(tmp, "wb").write(r.read()); os.replace(tmp, p)
        except (OSError, http.client.HTTPException) as ex:
            if not os.path.exists(p):  # an older cached copy is good enough
                unreachable(url, ex)
    return p


# 1. Business master file and ZIP -> county
bmf = {}
for i in (1, 2, 3, 4):
    p = fetch(f"https://www.irs.gov/pub/irs-soi/eo{i}.csv", f"eo{i}.csv")
    with open(p, newline="", encoding="latin-1") as fh:
        for r in csv.DictReader(fh):
            bmf[r["EIN"]] = r
me = bmf.get(EIN)
if not me:
    sys.exit(f"EIN {EIN} not in the IRS business master file")
state = me["STATE"]
ZIP = ZIP or (me["ZIP"] or "")[:5]
ntee_opt = opt("--ntee")
if ntee_opt:
    NTEE = tuple(x.strip().upper() for x in ntee_opt.split(",") if x.strip())
else:
    own = (me["NTEE_CD"] or "").upper()
    if not own or own.startswith("X"):
        sys.exit("the organization's NTEE is missing or religious: pass --ntee with the NTEE prefixes of its kind of work "
                 "(food pantry K3,P60; recovery F2; shelter or housing L4,P8,L2; pregnancy center P4,E4; clinic E3)")
    NTEE = (own[:2],)
rel = fetch("https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt", "zcta_county.txt", 365)
zc = {}
with open(rel, encoding="utf-8-sig") as f:
    for r in csv.DictReader(f, delimiter="|"):
        z = r["GEOID_ZCTA5_20"]
        if z:
            a = float(r["AREALAND_PART"] or 0)
            if z not in zc or a > zc[z][1]:
                zc[z] = (r["GEOID_COUNTY_20"], a)
my_county = zc.get(ZIP, (None,))[0]


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


cands = []
for e, r in bmf.items():
    if e == EIN or r["STATE"] != state or r["SUBSECTION"] != "03" or r["FOUNDATION"] in ("02", "03", "04"):
        continue  # skip private foundations themselves (FOUNDATION 02-04); peers are public charities
    if not (r["NTEE_CD"] or "").upper().startswith(NTEE):
        continue
    rev = num(r["REVENUE_AMT"])
    if rev < 25_000 or (REV and not (REV / 10 <= rev <= REV * 10)):
        continue
    z = (r["ZIP"] or "")[:5]
    tier = 0 if my_county and zc.get(z, (None,))[0] == my_county else 1 if z[:3] == ZIP[:3] else 2
    gap = abs((rev or 1) - (REV or rev or 1)) / max(REV or rev or 1, 1)
    cands.append((tier, gap, e, r["NAME"], r["CITY"], rev))
cands.sort()
# Local peers only (same county, then same 3-digit ZIP area): their funders are the ones that give in this area.
# The rest of the state is used only when fewer than 8 local peers exist, and those leads are marked.
local = [c for c in cands if c[0] <= 1][:30]
peers = local if len(local) >= 8 else (local + [c for c in cands if c[0] == 2])[:12]
if not peers:
    sys.exit("no peers found: widen --ntee")

# 2. Funders of the peers (free grants index; a 404 means no foundation grants on record)
INDEX = "https://funders.opengrants.io"


def grants_of(ein):
    """Every grant on record for this peer; [] when it has none (a 404); None when the page couldn't be read."""
    html = None
    for attempt in range(2):
        try:
            html = urllib.request.urlopen(urllib.request.Request(f"{INDEX}/recipients/{ein}", headers=UA),
                                          timeout=30).read().decode("utf-8", "ignore")
            break
        except urllib.error.HTTPError as ex:
            if ex.code == 404:
                return []
        except (OSError, http.client.HTTPException):
            pass
        time.sleep(2)
    if html is None:
        return None
    out = []
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        st = [data]
        while st:
            x = st.pop()
            if isinstance(x, list):
                st.extend(x)
            elif isinstance(x, dict):
                if x.get("@type") == "MonetaryGrant":
                    f = x.get("funder") or {}
                    yr = str(x.get("datePublished") or "")[:4]
                    out.append((f.get("name", "?"), re.sub(r"\D", "", f.get("taxID", "") or ""),
                                float((x.get("amount") or {}).get("value") or 0), int(yr) if yr.isdigit() else 0,
                                x.get("identifier")))
                st.extend(v for v in x.values() if isinstance(v, (list, dict)))
    seen, uniq = set(), []
    for g in out:
        if (g[4] or g[:4]) not in seen:
            seen.add(g[4] or g[:4]); uniq.append(g)
    return uniq


with ThreadPoolExecutor(5) as ex:
    res = list(ex.map(lambda p: grants_of(p[2]), peers))
unread = [p[3] for p, gs in zip(peers, res) if gs is None]
if len(unread) == len(peers):
    unreachable(INDEX, f"none of {len(peers)} peer pages could be read")
res = [gs or [] for gs in res]

# 3. Aggregate and drop pass-through money
PASS = re.compile(r"gift fund|giving fund|donor advised|donor-advised|philanthropic trust|schwab charitable|fidelity|vanguard charitable|"
                  r"paypal|amazonsmile|network for good|blackbaud|benevity|online giving|charities aid foundation|goodness|"
                  r"medwish|brightfunds|yourcause|cybergrants|givinga|daffy|renaissance charitable|bank of america charitable|"
                  r"national christian (charitable )?foundation|ncf|american endowment|t\.? ?rowe|morgan stanley global impact|"
                  r"jpmorgan|ubs donor|raymond james charitable|stifel|wells fargo charitable|truist charitable|"
                  r"edward jones charitable gift|greater kansas city community foundation|philanthropy fund|goldman sachs", re.I)
FED = re.compile(r"community foundation|federation|united way|jewish community", re.I)
agg = {}
for p, gs in zip(peers, res):
    for name, fein, amt, yr, _ in gs:
        if yr < NOW - 5 or not name or name == "?":
            continue
        k = fein or name.lower()
        a = agg.setdefault(k, {"name": name, "ein": fein, "peers": {}, "total": 0.0, "last": 0, "grants": []})
        a["peers"][p[2]] = p[3]
        a["total"] += amt
        a["last"] = max(a["last"], yr)
        a["grants"].append({"peer": p[3], "peer_city": p[4], "amount": amt, "year": yr})
        if p[0] <= 1:
            a.setdefault("local", set()).add(p[2])
dropped = []
keep = []
for a in agg.values():
    if PASS.search(a["name"]):
        dropped.append((a, "donor-advised fund or giving platform: gifts are donors' choices, not an open program")); continue
    if a["total"] < 500:
        dropped.append((a, "under $500 in five years (in-kind goods or token gifts)")); continue
    keep.append(a)
keep.sort(key=lambda a: (-len(a.get("local", ())), -len(a["peers"]), -a["last"], -a["total"]))
keep = keep[:40]

# 4. Newest IRS return for each remaining funder (free)
eins = [a["ein"] for a in keep if a["ein"]]
irs = {}
if eins:
    pr = subprocess.run([sys.executable, "-I", os.path.join(HERE, "irs_return.py")] + eins, capture_output=True, text=True, timeout=900)
    for line in pr.stdout.splitlines():
        try:
            d = json.loads(line); irs[d["ein"]] = d
        except ValueError:
            pass
final = []
for a in keep:
    d = irs.get(a["ein"].zfill(9) if a["ein"] else "", {})
    a["irs"] = {k: d.get(k) for k in ("found", "unreachable", "form", "tax_period", "city_state", "website", "preselected_only",
                                      "application", "verdict", "grants_count", "grants_paid_total") if k in d}
    st = (d.get("city_state") or "").split(", ")[-1] if d.get("found") else ""
    if d.get("form") in ("990", "990EZ") and FED.search(a["name"]) and st and st != state:
        dropped.append((a, f"out-of-state {('federation' if 'federation' in a['name'].lower() else 'community foundation')}: donor-advised gifts")); continue
    v = d.get("verdict") or ""
    site = (d.get("website") or "").strip()
    if v.startswith("closed") and (not site or site.upper() in ("N/A", "NA", "NONE", "0")):
        dropped.append((a, "closed per its newest IRS return: preselected only, no application section, no website")); continue
    if v.startswith("closed"):
        a["note"] = f"return says preselected only, but it lists a website ({site}): check whether the site invites requests"
    final.append(a)

def verdict_text(i):
    if i.get("unreachable"):
        return "IRS site unreachable: return not checked"
    if not i.get("found"):
        return "return not in IRS e-file data yet: check its website or Granted"
    if i.get("form") in ("990", "990EZ"):
        return "public charity (no preselected box): check its website for how to apply"
    return i.get("verdict") or ""


peer_rows = [{"ein": p[2], "name": p[3], "city": p[4], "revenue": p[5]} for p in peers]
json.dump({"organization_ein": EIN, "state": state, "county_fips": my_county, "ntee": NTEE, "peers": peer_rows,
           "funders": [{"name": a["name"], "ein": a["ein"], "peers_funded": len(a["peers"]), "peer_names": sorted(a["peers"].values()),
                        "total_5yr": round(a["total"]), "last_year": a["last"], "grants": a["grants"][:12], "irs": a["irs"],
                        "note": a.get("note", ""), "source": f"https://funders.opengrants.io/funders/{a['ein']}" if a["ein"] else ""}
                       for a in final],
           "dropped": [{"name": a["name"], "ein": a["ein"], "peers_funded": len(a["peers"]), "reason": why} for a, why in dropped]},
          open(os.path.join(out_dir, "peers.json"), "w"), indent=1)
with open(os.path.join(out_dir, "peers.md"), "w") as fh:
    fh.write(f"# Funders of similar groups nearby ({len(peers)} peers, NTEE {', '.join(NTEE)}, {state})\n\n")
    fh.write("Leads only: each one still needs the usual checks. Peers: " + "; ".join(f"{p[3]} ({p[4]})" for p in peers) + "\n\n")
    if unread:
        fh.write(f"**Incomplete:** the grants page of {len(unread)} peers couldn't be read ({'; '.join(unread)}).\n\n")
    fh.write("| Funder | EIN | Peers funded | 5-yr total to peers | Last | Newest IRS return |\n|---|---|---|---|---|---|\n")
    for a in final:
        i = a["irs"]
        fh.write(f"| {a['name']} | {a['ein']} | {len(a['peers'])} | ${a['total']:,.0f} | {a['last']} | "
                 f"{(i.get('form') or '?')} {str(i.get('tax_period') or '')[:4]}: {verdict_text(i)} {a.get('note','')} |\n")
    fh.write("\n## Dropped\n" + "\n".join(f"- {a['name']} ({len(a['peers'])} peers): {why}" for a, why in dropped) + "\n")
if unread:
    print(f"WARNING: the grants page of {len(unread)} of {len(peers)} peers couldn't be read; the leads below are incomplete")
print(f"{len(peers)} peers ({sum(1 for p in peers if p[0] <= 1)} local); {len(final)} funder leads kept, {len(dropped)} dropped -> {out_dir}/peers.md")
for a in final[:15]:
    print(f"  {len(a['peers'])} peers | ${a['total']:>9,.0f} | {a['last']} | {a['name']} | {verdict_text(a['irs'])[:70]}")
