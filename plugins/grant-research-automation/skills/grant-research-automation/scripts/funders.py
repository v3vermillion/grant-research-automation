#!/usr/bin/env python3
"""Count a charity's institutional funders from the public grants index at funders.opengrants.io (free, no tool credits).

Usage: python3 -I funders.py EIN [EIN ...]
Prints one JSON line per EIN: funders, grants, total, last 3 years total, top funder and its share, verdict.
The index is built from foundations' tax returns, so it misses government grants and individual donors;
it is a fair test of "has this group already found the foundations?", which is what the gift adds.
Exit 3 for an EIN if the page can't be read (then use Candid search_organizations, free, as the fallback).
"""
import json, re, sys, urllib.request, urllib.error, collections, datetime

THIS_YEAR = datetime.date.today().year
WELL_FUNDED_FUNDERS = 15
WELL_FUNDED_DOLLARS = 1_000_000  # five-year total


def check(ein):
    ein = re.sub(r"\D", "", ein).zfill(9)
    url = f"https://funders.opengrants.io/recipients/{ein}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        if e.code == 404:  # not in the index: no foundation grants found on any funder's return
            return dict(ein=ein, ok=True, title="not in index", funders=0, grants=0, total=0, last3=0, five_year=0,
                        top_funder="none", top_share=0, verdict="no foundation grants on record: a list adds the most"), 0
        return dict(ein=ein, ok=False, error=str(e)), 3
    except Exception as e:
        return dict(ein=ein, ok=False, error=str(e)), 3
    grants = []
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except Exception:
            continue
        stack = [data]
        while stack:
            x = stack.pop()
            if isinstance(x, list):
                stack.extend(x)
            elif isinstance(x, dict):
                if x.get("@type") == "MonetaryGrant":
                    amt = (x.get("amount") or {}).get("value") or 0
                    yr = str(x.get("datePublished") or "")[:4]
                    grants.append(((x.get("funder") or {}).get("name", "?"), float(amt or 0), int(yr) if yr.isdigit() else None,
                                   x.get("identifier")))
                stack.extend(v for v in x.values() if isinstance(v, (list, dict)))
    seen, uniq = set(), []
    for g in grants:
        key = g[3] or g[:3]
        if key not in seen:
            seen.add(key); uniq.append(g)
    title = re.search(r"<title>([^<]*)</title>", html)
    title = title.group(1) if title else ""
    by = collections.Counter()
    recent = collections.Counter()
    five = 0.0
    for f, a, y, _ in uniq:
        by[f] += a
        if y and y >= THIS_YEAR - 3:
            recent[f] += a
        if y and y >= THIS_YEAR - 5:
            five += a
    total = sum(by.values())
    rtotal = sum(recent.values())
    top, top_amt = (recent.most_common(1)[0] if recent else (by.most_common(1)[0] if by else ("none", 0)))
    share = top_amt / (rtotal or total) if (rtotal or total) else 0
    n = len(by)
    m = re.search(r"(\d+) funders?", title)
    if m:
        n = max(n, int(m.group(1)))
    if n >= WELL_FUNDED_FUNDERS or five >= WELL_FUNDED_DOLLARS:
        verdict = "well funded: skip (a list adds little)"
    elif n == 0:
        verdict = "no foundation grants on record: a list adds the most"
    elif share >= 0.5:
        verdict = f"depends on one funder ({top}, {share:.0%} of recent grants): a list adds a lot"
    elif n <= 5:
        verdict = "few funders: a list adds a lot"
    else:
        verdict = "some funders: a list still helps"
    return dict(ein=ein, ok=True, title=title, funders=n, grants=len(uniq), total=round(total), last3=round(rtotal),
                five_year=round(five), top_funder=top, top_share=round(share, 2), verdict=verdict), 0


rc = 0
for e in sys.argv[1:]:
    out, code = check(e)
    rc = max(rc, code)
    print(json.dumps(out))
sys.exit(rc)
