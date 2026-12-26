#!/usr/bin/env python3
"""Add the funder test to the top of the need ranking and give the order for the web checks (free, no tool credits).

Usage: python3 -I shortlist.py OUT_DIR [--n 50]
Reads OUT_DIR/ranked.json (from find_next.py), runs funders.py on the top N in 4 parallel threads, and writes
OUT_DIR/shortlist.json and OUT_DIR/shortlist.md, sorted by final score = need score + funder points.

Funder points (from funders.opengrants.io, built from foundations' tax returns):
  well funded (15+ funders or $1M+ in five years)  -> dropped: a list adds little
  no foundation grants on record                    -> +8
  3 or fewer funders, or one funder gives 50%+      -> +6
  4 to 9 funders                                    -> +2
  10 to 14 funders                                  -> -4
  plus five-year grants under 10% of a year's revenue -> +4, under 50% -> +2
The best possible bonus is +12, so the list stops at the first candidate that cannot beat the leader even with it.
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

OUT = sys.argv[1]
N = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 50
HERE = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(OUT, "ranked.json")))
# Goods-heavy charities (mostly pantries) are corrected to a cash basis first, on a wider pool, then the top N are kept.
rows = [dict(r) for r in data["rows"][:N + 40]]
def cash_points(m, ez=False):
    """Same cash scale as find_next.py."""
    if m < 0.25: return 18
    if m < 1: return 18 if ez else 25
    if m < 3: return 14 if ez else 20
    if m < 6: return 12
    if m < 12: return 5
    return 0


# In-kind-heavy charities (mostly pantries): judge size and cash runway on a cash basis from the return itself (free).
ik = [r for r in rows if r.get("inkind")]
if ik:
    try:
        lines = subprocess.run([sys.executable, "-I", os.path.join(HERE, "irs_return.py")] + [r["ein"] for r in ik],
                               capture_output=True, text=True, timeout=600).stdout.splitlines()
    except subprocess.TimeoutExpired:
        lines = []  # each candidate below then says its cash basis wasn't checked
    got = {}
    for line in lines:
        try:
            d = json.loads(line); got[d["ein"]] = d
        except Exception:
            pass
    for r in ik:
        d = got.get(r["ein"].zfill(9), {})
        if d.get("found") and d.get("cash_revenue") is not None:
            r["cash_revenue"], r["noncash"] = d["cash_revenue"], d.get("noncash_contributions", 0)
            m = d.get("months_cash_cash_basis")
            if d["cash_revenue"] > 2_500_000 or d["cash_revenue"] < 75_000:
                r["drop_reason"] = f"cash revenue ${d['cash_revenue']:,} after ${r['noncash']:,} in donated goods is outside $75K-$2.5M"
            elif m is not None:
                new = cash_points(m)
                r["score"] = round(r["score"] - r.get("cash_points", 0) + new, 1)
                r["months_cash"] = m
                r["why"] = [w for w in r["why"] if not w.startswith("cash ")] + [
                    f"cash {m:.1f} months on a cash basis (${r['noncash']:,} of revenue was donated goods, tax year {d['tax_period'][:4]})"]
        else:
            why_not = "IRS e-file site unreachable" if d.get("unreachable") else "return not in IRS e-file data"
            r["why"].append(f"in-kind heavy: cash basis not checked ({why_not}); treat size and cash as rough")
    dropped = [r for r in rows if r.get("drop_reason")]
    rows = [r for r in rows if not r.get("drop_reason")]
    for r in dropped:
        print(f"dropped on a cash basis: {r['name']} - {r['drop_reason']}")
rows = sorted(rows, key=lambda r: (-r["score"], -r["poverty"]))[:N]


def fund(r):
    try:
        p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "funders.py"), r["ein"]], capture_output=True, text=True, timeout=90)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, ValueError, IndexError) as ex:
        return {"ok": False, "error": str(ex)[-200:]}


with ThreadPoolExecutor(4) as ex:
    results = list(ex.map(fund, rows))




out = []
for r, f in zip(rows, results):
    r = dict(r)
    r["funders"] = f
    if not f.get("ok"):
        r["funder_points"] = 0
        r["funder_note"] = "funder index unreadable: check Candid search_organizations (free) by EIN"
    else:
        n, five, share = f["funders"], f["five_year"], f["top_share"]
        if "well funded" in f["verdict"]:
            continue
        pts = 8 if n == 0 else 6 if (n <= 3 or share >= 0.5) else 2 if n <= 9 else -4
        rev = r["newest_revenue"] or r["revenue"]
        ratio = five / rev if rev else 0
        pts += 4 if ratio < 0.10 else 2 if ratio < 0.50 else 0
        r["funder_points"] = pts
        r["funder_note"] = f"{n} funders, ${five:,} in 5 yrs (top: {f['top_funder']}, {share:.0%}) - {f['verdict']}"
    r["final"] = round(r["score"] + r["funder_points"], 1)
    out.append(r)

out.sort(key=lambda r: (-r["final"], -r["poverty"]))
# candidates below the cutoff can't beat the N-th need score + 12, so they need no web check yet
floor = data["rows"][N - 1]["score"] + 12 if len(data["rows"]) >= N else -1
json.dump(dict(built=data["built"], n=N, floor=floor, rows=out), open(os.path.join(OUT, "shortlist.json"), "w"), indent=1)
with open(os.path.join(OUT, "shortlist.md"), "w") as fh:
    fh.write(f"# Web-check order (final score = need + funder points), built {data['built']}\n\n")
    fh.write(f"Anything ranked below #{N} in ranked.json scores at most {floor:.1f}; if every candidate above that fails, rerun with a larger --n.\n\n")
    for i, r in enumerate(out, 1):
        fh.write(f"{i}. **{r['name']}** ({r['city']}, {r['state']}) EIN {r['ein']} - final {r['final']} (need {r['score']} + funders {r['funder_points']})\n")
        fh.write(f"   {'; '.join(r['why'])}\n   Funders: {r['funder_note']}\n")
print(f"{len(out)} candidates after the funder test (top {N} of {data['count']}); web-check order in {OUT}/shortlist.md")
for i, r in enumerate(out[:12], 1):
    print(f"{i:>2}. {r['final']:>5} | {r['name'][:44]:44} | {r['city']}, {r['state']} | {r['ein']} | pov {r['poverty']}% | {r['funder_note'][:60]}")
