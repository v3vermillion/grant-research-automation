#!/usr/bin/env python3
"""Rank U.S. human-service charities by need, using free public data only (no tool credits).

Screens 501(c)(3) charities that file a Form 990 or 990-EZ, do direct human-service work and report roughly $100K to
$2.5M in yearly revenue (up to $10M when most of it is donated goods; shortlist.py then re-checks those on a cash
basis). Without --any-faith it keeps only charities with a Christian name or a religion NTEE code; the skill passes
--any-faith unless the request says "christian".

Usage: python3 -I find_next.py OUT_DIR [--done done_orgs.csv] [--skip "Name, ST; Name"] [--skip-file names.txt]
                                [--state OH] [--any-faith] [--top 25]
  --any-faith           consider every mission, not only Christian ones
  --state ST            only charities in this state
  --skip / --skip-file  more organizations already served or ruled out, by name (one per line in the file; an
                        optional ", ST" limits the match to that state). Use them for names found in memory, Project
                        docs or the request that the done list may not have yet.

Data (downloaded once, cached 30 days in ~/.grant_finder_cache):
  IRS SOI annual extracts (Form 990 and 990-EZ, newest two years)  -> revenue, expenses, cash, liabilities
  IRS Exempt Organizations Business Master File (eo1-eo4.csv)       -> name, city, NTEE, newest filing
  Census ZCTA-to-county file + SAIPE county poverty estimates        -> poverty rate where the charity is

Writes OUT_DIR/ranked.json (every candidate, scored) and OUT_DIR/top.md (the top list, with the reasons).
Exit 2 if a data source can't be reached, with the URL, so the run can say exactly what failed.
"""
import csv, datetime, io, json, os, re, sys, time, urllib.request, zipfile

csv.field_size_limit(10**9)
args = sys.argv[1:]
if not args:
    sys.exit(__doc__)
OUT = args[0]
def opt(name, default=None):
    return args[args.index(name) + 1] if name in args else default
DONE = opt("--done")
STATE = opt("--state")
TOP = int(opt("--top", "25"))
ANY = "--any-faith" in args
os.makedirs(OUT, exist_ok=True)
CACHE = os.path.expanduser("~/.grant_finder_cache")
os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (grant-finder; research)"}
NOW = datetime.date.today()


def fetch(url, name, max_age_days=30):
    path = os.path.join(CACHE, name)
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age_days * 86400 and os.path.getsize(path) > 1000:
        return path
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=300) as r, open(path + ".part", "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
            os.replace(path + ".part", path)
            return path
        except Exception as e:
            err = e
            time.sleep(3)
    print(f"DATA SOURCE UNREACHABLE: {url} ({err})")
    sys.exit(2)


def num(x):
    try:
        return float(x)
    except Exception:
        return None


# ---------- 1. find the newest IRS extract files ----------
page = open(fetch("https://www.irs.gov/statistics/soi-tax-stats-annual-extract-of-tax-exempt-organization-financial-data",
                  "irs_extract_page.html", 7), encoding="utf-8", errors="ignore").read()
links = {}
for m in re.finditer(r'/pub/irs-soi/(\d{2})eoextract(990EZ|990ez|ez|990)\.zip', page):
    yy, kind = int(m.group(1)), ("ez" if "ez" in m.group(2).lower() else "990")
    links.setdefault((yy, kind), "https://www.irs.gov" + m.group(0))
years = sorted({yy for yy, k in links if (yy, "990") in links and (yy, "ez") in links}, reverse=True)[:2]
if len(years) < 2:
    print("DATA SOURCE CHANGED: could not find two years of IRS extracts on the IRS page")
    sys.exit(2)

# ---------- 2. master file: names, places, NTEE, newest filing ----------
bmf = {}
for i in range(1, 5):
    p = fetch(f"https://www.irs.gov/pub/irs-soi/eo{i}.csv", f"eo{i}.csv", 30)
    with open(p, newline="", encoding="latin-1") as f:
        for r in csv.DictReader(f):
            if r["SUBSECTION"] != "03" or r["FILING_REQ_CD"] != "01" or r["AFFILIATION"] == "9":
                continue  # 501(c)(3)s filing a 990 or 990-EZ (990-N filers fail the info gate); no chapters of national groups
            bmf[r["EIN"].zfill(9)] = r

# ---------- 3. financial extracts ----------
fin = {}  # ein -> list of yearly dicts
for yy in years:
    for kind in ("990", "ez"):
        p = fetch(links[(yy, kind)], f"{yy}{kind}.zip", 60)
        z = zipfile.ZipFile(p)
        name = [n for n in z.namelist() if n.lower().endswith(".csv")][0]
        with z.open(name) as raw:
            for r in csv.DictReader(io.TextIOWrapper(raw, encoding="latin-1", newline="")):
                ein = r["EIN"].zfill(9)
                if ein not in bmf:
                    continue
                if kind == "990":
                    d = dict(tp=r["tax_pd"], form="990", rev=num(r["totrevenue"]) or 0, exp=num(r["totfuncexpns"]) or 0,
                             cash=(num(r["nonintcashend"]) or 0) + (num(r["svngstempinvend"]) or 0),
                             liab=num(r["totliabend"]) or 0, assets=num(r["totassetsend"]) or 0,
                             land=num(r["lndbldgsequipend"]) or 0, contrib=num(r["totcntrbgfts"]) or 0,
                             inkind=(r.get("recvnoncashcd") or "").strip().upper() in ("Y", "1"))
                else:
                    d = dict(tp=r["taxpd"], form="990-EZ", rev=num(r["totrevnue"]) or 0, exp=num(r["totexpns"]) or 0,
                             cash=None, liab=num(r["totliabend"]) or 0, assets=num(r["totassetsend"]) or 0,
                             land=None, contrib=num(r["totcntrbs"]) or 0, inkind=False)
                lst = fin.setdefault(ein, [])
                if not any(x["tp"] == d["tp"] for x in lst):
                    lst.append(d)

# ---------- 4. poverty by county ----------
rel = fetch("https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt", "zcta_county.txt", 365)
zc = {}
with open(rel, encoding="utf-8-sig") as f:
    for r in csv.DictReader(f, delimiter="|"):
        z = r["GEOID_ZCTA5_20"]
        if z:
            a = float(r["AREALAND_PART"] or 0)
            if z not in zc or a > zc[z][1]:
                zc[z] = (r["GEOID_COUNTY_20"], a)
saipe = None
for y in range(NOW.year - 1, NOW.year - 6, -1):
    url = f"https://www2.census.gov/programs-surveys/saipe/datasets/{y}/{y}-state-and-county/est{str(y)[2:]}all.xls"
    cached = os.path.join(CACHE, f"saipe{y}.xls")
    if os.path.exists(cached) and time.time() - os.path.getmtime(cached) < 30 * 86400:
        saipe, saipe_year = cached, y
        break
    try:
        req = urllib.request.Request(url, headers=UA, method="HEAD")
        urllib.request.urlopen(req, timeout=30)
        saipe = fetch(url, f"saipe{y}.xls", 365)
        saipe_year = y
        break
    except Exception:
        continue
if not saipe:
    print("DATA SOURCE UNREACHABLE: Census SAIPE county poverty files")
    sys.exit(2)
try:
    import xlrd
except ImportError:
    os.system(f"{sys.executable} -m pip install -q --break-system-packages xlrd >/dev/null 2>&1")
    import xlrd
sh = xlrd.open_workbook(saipe).sheet_by_index(0)
pov = {}
for i in range(4, sh.nrows):
    v = sh.row_values(i)
    try:
        st = f"{int(float(v[0])):02d}"; co = f"{int(float(v[1])):03d}"  # codes come as text or as numbers
    except Exception:
        continue
    if co != "000":
        try:
            pov[st + co] = (float(v[7]), v[3])
        except Exception:
            pass

# ---------- 5. done list ----------
def norm(s):
    s = re.sub(r"[^A-Z0-9 ]", " ", s.upper())
    s = re.sub(r"\b(INC|INCORPORATED|CORP|CORPORATION|THE|OF|LTD|CO|MINISTRY|MINISTRIES|FOUNDATION)\b", " ", s)
    return " ".join(s.split())
done_eins, done_names = set(), set()
if DONE and os.path.exists(DONE):
    for r in csv.DictReader(open(DONE, encoding="utf-8")):
        if r.get("ein"):
            done_eins.add(re.sub(r"\D", "", r["ein"]).zfill(9))
        done_names.add((norm(r["name"]), (r.get("state") or "").upper()))

skip_sets = []
raw_skip = [x for x in (opt("--skip") or "").split(";") if x.strip()]
if opt("--skip-file") and os.path.exists(opt("--skip-file")):
    raw_skip += [l for l in open(opt("--skip-file"), encoding="utf-8").read().splitlines() if l.strip()]
for x in raw_skip:
    m = re.match(r"^(.*?)(?:,\s*([A-Z]{2}))?\s*$", x.strip())
    toks = set(norm(m.group(1)).split())
    if toks:
        skip_sets.append((toks, m.group(2) or ""))


def skipped(name, st):
    t = set(norm(name).split())
    for toks, sst in skip_sets:
        if sst and sst != st:
            continue
        if t == toks or (len(toks) >= 2 and (toks <= t or t <= toks)):
            return True
    return False


# ---------- 6. filters and score ----------
CHR = re.compile(r"\b(MINISTR\w*|MISSIONS?|GOSPEL|CHRIST\w*|JESUS|BIBLE|FAITH|GODS?|GRACE|CHURCH\w*|CATHOLIC|LUTHERAN|BAPTIST|METHODIST|PRESBYTERIAN|EPISCOPAL|NAZARENE|PENTECOSTAL|MENNONITE|ST VINCENT|LOAVES|FISHES|SAMARITANS?|MANNA|BETHEL|BETHANY|BETHLEHEM|BETHESDA|EMMANUEL|IMMANUEL|SHEPHERDS?|TEEN CHALLENGE|DREAM CENTER|COVENANT|ZION|KINGDOM|AGAPE|CALVARY|REDEEM\w*|TRINITY|GLORY|BLESS\w*|DISCIPLES?|NEHEMIAH|ISAIAH|TABITHA|DORCAS|MERCY|GOOD NEWS|LIGHTHOUSE|LIGHT HOUSE|HOPE MISSION|RESCUE MISSION|UNION MISSION|HIS HANDS|HIS HOUSE)\b")
SKIP = re.compile(r"\b(SCHOOL|ACADEMY|COLLEGE|UNIVERSITY|SEMINARY|RADIO|TELEVISION|BROADCAST\w*|CEMETERY|FOUNDATION|FDN|ENDOWMENT|FUND|TRUST|CHOIR|MUSIC|THEAT\w*|PUBLISH\w*|BOOKS?|RETIREMENT|MANOR|APARTMENTS?|TOWERS?|SENIOR LIVING|NURSING|HOSPITAL|HEALTH SYSTEM|MEDICAL CENTERS?|AUXILIARY|GUILD|ALUMNI|BOOSTER\w*|HOUSING SERVICES|HOUSING CORP\w*|HOUSING ASSOCIATION|CONFERENCE OF|DIOCESE|ARCHDIOCESE|YOUNG MENS|YOUNG WOMENS|YMCA|YWCA|SALVATION ARMY|GOODWILL|HABITAT FOR HUMANITY|PROPERTIES|CHILD CARE|CHILDCARE|DAY CARE|DAYCARE|EARLY LEARNING|PRESCHOOL|LEARNING CENTER|CHILD DEVELOPMENT)\b")
GOODS = re.compile(r"\b(FOOD|PANTRY|PANTRIES|HUNGER|FEED\w*|MANNA|LOAVES|CLOTHING|CLOSET|THRIFT|BENEVOLENCE|STOREHOUSE)\b")
SERVICE_WORDS = re.compile(r"\b(PANTRY|SHELTER|RESCUE MISSION|GOSPEL MISSION|UNION MISSION|CITY MISSION|HOMELESS|FOOD|MEALS?|SOUP|KITCHEN|RECOVERY|PREGNANCY|MATERNITY|CLOTHING|CLOSET|CRISIS|CLINIC|HOUSING|DREAM CENTER|COMMUNITY CENTER|CARE CENTER|BENEVOLENCE|EMERGENCY|HUNGER|FEED\w*|LOAVES|SAFE HOUSE|HOPE HOUSE|TRANSITIONAL|REHAB\w*)\b")
NOT_SERVICE = re.compile(r"\b(APOLOGETIC\w*|EVANGEL\w*|EVANGELISTIC|CRUSADES?|REVIVAL|PROPHETIC|WORSHIP|PRAISE|MEDIA|FILMS?|PRODUCTIONS?|CHRISTIAN SCIENTISTS?|BIBLE STUDY|DISCIPLESHIP|TEACHING|PASTORS?|CLERGY|MISSIONARY|MISSIONARIES|INTERNATIONAL|GLOBAL|WORLD|NATIONS|AFRICA\w*|HAITI\w*|INDIA|ASIA|RUSSIA\w*|UKRAIN\w*|KENYA|UGANDA|MEXICO|LATIN|ISRAEL|CHINA|PHILIPPIN\w*)\b")
BASIC = ("K", "L40", "L41", "L80", "L99", "P20", "P29", "P60", "P85", "F20", "F21", "F22", "E3", "P46")
SERVICE = ("K", "L4", "L8", "L9", "P2", "P4", "P5", "P6", "P7", "P8", "P9", "F2", "F3", "E3", "O")
tp_cut = f"{NOW.year - 2}{NOW.month:02d}"

rows = []
for ein, lst in fin.items():
    b = bmf[ein]
    name, ntee = b["NAME"], (b["NTEE_CD"] or "")
    if ein in done_eins or (norm(name), b["STATE"]) in done_names or skipped(name, b["STATE"]):
        continue
    if STATE and b["STATE"] != STATE:
        continue
    if SKIP.search(name) or NOT_SERVICE.search(name):
        continue
    christian = bool(CHR.search(name)) or ntee.startswith("X")
    if not ANY and not christian:
        continue
    if ntee.startswith("X"):
        # religion-coded: keep only names that say what direct help they give
        if not SERVICE_WORDS.search(name):
            continue
    elif not ntee.startswith(SERVICE):
        continue
    lst.sort(key=lambda x: x["tp"], reverse=True)
    cur = lst[0]
    prev = lst[1] if len(lst) > 1 else None
    newest_tp = max(cur["tp"], b["TAX_PERIOD"] or "")
    if newest_tp < tp_cut:
        continue  # no 990 / 990-EZ within 2 years
    bmf_rev, bmf_assets = num(b["REVENUE_AMT"]), num(b["ASSET_AMT"])
    rev_now = bmf_rev if (b["TAX_PERIOD"] or "") > cur["tp"] and bmf_rev else cur["rev"]
    # Donated goods (food above all) pass through a pantry's books as revenue and expense, so a small pantry can report
    # millions. Those (990 box "received noncash > $25K") get a wider size gate here; shortlist.py then reads the return's
    # in-kind figure and judges size and cash on a cash basis (tested: one pantry with $5.4M revenue, $142K in cash).
    # The IRS extract's noncash flag is unreliable (one pantry: flag "N", $5.3M in donated goods), so goods-heavy
    # charities are also recognised by NTEE code or name.
    goods = bool(cur.get("inkind")) or ntee.startswith(("K3", "P60", "P29")) or bool(GOODS.search(name))
    big = 10_000_000 if goods else 2_500_000
    if not (100_000 <= cur["rev"] <= big) or not (75_000 <= rev_now <= big * 1.1) or cur["exp"] <= 0:
        continue
    monthly = cur["exp"] / 12
    if cur["form"] == "990":
        months = cur["cash"] / monthly
    else:
        months = max(cur["assets"] - cur["liab"], 0) / monthly  # 990-EZ has no cash line; buildings can inflate this
    ez = cur["form"] != "990"
    z = (b["ZIP"] or "")[:5]
    c = zc.get(z)
    p = pov.get(c[0]) if c else None
    if not p:
        continue
    deficit = (cur["exp"] - cur["rev"]) / cur["exp"]
    prev_def = prev and prev["exp"] > prev["rev"]
    yoy = (cur["rev"] - prev["rev"]) / prev["rev"] if prev and prev["rev"] > 0 else None
    newer = (b["TAX_PERIOD"] or "") > cur["tp"] and bmf_rev is not None
    new_chg = (bmf_rev - cur["rev"]) / cur["rev"] if newer and cur["rev"] else None
    assets_chg = (bmf_assets - cur["assets"]) / cur["assets"] if newer and bmf_assets is not None and cur["assets"] > 0 else None

    s, why = 0.0, []
    s += min(p[0], 35) / 35 * 35
    why.append(f"county poverty {p[0]}% ({p[1]})")
    s0 = s
    if months < 0.25:
        s += 18; why.append(f"cash under 1 week of costs ({months:.2f} mo) - check it is still open")
    elif months < 1:
        s += 18 if ez else 25; why.append(f"cash {months:.1f} months" + (" (990-EZ: net assets, rough)" if ez else ""))
    elif months < 3:
        s += 14 if ez else 20; why.append(f"cash {months:.1f} months" + (" (990-EZ: net assets, rough)" if ez else ""))
    elif months < 6:
        s += 12; why.append(f"cash {months:.1f} months")
    elif months < 12:
        s += 5
    cash_pts = s - s0
    if deficit >= 0.05:
        s += 8; why.append(f"deficit {deficit*100:.0f}% of costs ({cur['tp'][:4]})")
    if prev_def:
        s += 5; why.append(f"also a deficit in {prev['tp'][:4]}")
    if new_chg is not None and new_chg <= -0.10:
        s += 10; why.append(f"newest return ({b['TAX_PERIOD'][:4]}) revenue down {abs(new_chg)*100:.0f}%")
    if yoy is not None and yoy <= -0.10:
        s += 4; why.append(f"revenue down {abs(yoy)*100:.0f}% {prev['tp'][:4]}->{cur['tp'][:4]}")
    if new_chg is not None and new_chg >= 0.15 and (assets_chg or 0) > 0:
        s -= 12; why.append(f"recovering: newest revenue up {new_chg*100:.0f}%")
    if ntee.startswith(BASIC) or SERVICE_WORDS.search(name):
        s += 10; why.append("basic-needs service (food, shelter, recovery, emergency aid, clinic)")
    rows.append(dict(ein=ein, name=name, city=b["CITY"], state=b["STATE"], zip=z, ntee=ntee, form=cur["form"],
                     tax_year=cur["tp"][:4], revenue=round(cur["rev"]), expenses=round(cur["exp"]),
                     cash=None if cur["cash"] is None else round(cur["cash"]), liabilities=round(cur["liab"]),
                     months_cash=round(months, 2), newest_filing=b["TAX_PERIOD"], newest_revenue=bmf_rev,
                     newest_assets=bmf_assets, poverty=p[0], county=p[1], christian_by_name=christian,
                     inkind=goods, cash_points=cash_pts, cash_points_ez=ez,
                     score=round(s, 1), why=why))

rows.sort(key=lambda r: -r["score"])
for i, r in enumerate(rows, 1):
    r["rank"] = i
json.dump(dict(built=str(NOW), irs_years=[2000 + y for y in years], saipe_year=saipe_year, count=len(rows), rows=rows),
          open(os.path.join(OUT, "ranked.json"), "w"), indent=1)
with open(os.path.join(OUT, "top.md"), "w") as f:
    f.write(f"# Need ranking, built {NOW} from IRS extracts {[2000+y for y in years]} and Census SAIPE {saipe_year}\n\n")
    f.write(f"{len(rows)} candidates passed the data filters. Top {TOP}:\n\n")
    for r in rows[:TOP]:
        f.write(f"{r['rank']}. **{r['name']}** ({r['city']}, {r['state']}) EIN {r['ein']} - score {r['score']}\n")
        f.write(f"   {r['form']} {r['tax_year']}: revenue ${r['revenue']:,}, costs ${r['expenses']:,}; newest filing {r['newest_filing']} revenue {r['newest_revenue']}\n")
        f.write("   " + "; ".join(r["why"]) + "\n")
print(f"{len(rows)} candidates. Top {min(TOP, len(rows))} written to {OUT}/top.md")
for r in rows[:min(TOP, 15)]:
    print(f"{r['rank']:>3}. {r['score']:>5} | {r['name'][:46]:46} | {r['city']}, {r['state']} | {r['ein']} | pov {r['poverty']}% | cash {r['months_cash']} mo | rev {r['revenue']:,} -> {r['newest_revenue']}")
