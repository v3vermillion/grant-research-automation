#!/usr/bin/env python3
"""Grade research fragment files so thin work is caught and rerun (replaces a human reading each report).

Usage: python3 grade_fragment.py WORK_DIR [--mode standard|deep] [--only ID]
Grades every WORK_DIR/research/*.json and writes WORK_DIR/grades.json. Exit 1 if any file fails.
--only ID grades just research/ID.json the moment that agent finishes and updates its entry in grades.json,
so a thin report can be rerun while the other agents are still working.
Checks are hard to game: they look at evidence, not volume alone.
  - file parses and has the Block C keys
  - prospects: >= 3 (a fragment may instead state "low_yield": "<reason>" with >= 1 prospect)
  - every prospect has >= 1 source URL; >= 60% of prospects cite a non-aggregator (official) source
  - >= 50% of prospects carry an eligibility quote (exact words; anything labeled a paraphrase doesn't count)
    or an explicit "none found" faith rule
  - search log: >= 15 distinct queries (standard) / 25 (deep), OR >= 12 with a "SATURATED" line
    (2-AC, 2-A and 2-C fill gaps Step 1 left, so they need >= 10, OR >= 8 with a "SATURATED" line)
  - >= 3 rejected funders with reasons (shows real screening happened)
Step 2 reports (2-AC, 2-B) are graded only on parse, keys and search log.
"""
import glob
import json
import os
import re
import sys

work = sys.argv[1]
mode = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else "standard"
MIN_Q = 25 if mode == "deep" else 15
AGG = re.compile(r"instrumentl|grantable|causeiq|candid\.org|guidestar|grantmakers\.io|grantedai|philanthropy\.org|"
                 r"foundationcenter|impala|grantexec|grantstation|zeffy|benevity|propublica|charitynavigator|"
                 r"foundationsearch|cause iq|fconline|grantwatch|instrumentl", re.I)
only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
grades_path = os.path.join(work, "grades.json")
results, failed = {}, 0
paths = sorted(glob.glob(os.path.join(work, "research", "*.json")))
if only:
    paths = [x for x in paths if os.path.splitext(os.path.basename(x))[0] == only]
    if not paths:
        sys.exit(f"no file research/{only}.json yet")
for path in paths:
    frag = os.path.splitext(os.path.basename(path))[0]
    problems = []
    try:
        d = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        results[frag] = {"pass": False, "problems": [f"not valid JSON: {e}"]}
        failed += 1
        continue
    if not isinstance(d, dict):
        results[frag] = {"pass": False, "problems": ["the file must hold one JSON object in the Block C shape"]}
        failed += 1
        continue
    foundation = frag.startswith("2-")
    for k in ["prospects", "rejected", "search_log"]:
        if k not in d:
            problems.append(f"missing key '{k}'")
    P = d.get("prospects", []) or []
    if any(not isinstance(p, dict) for p in P):
        problems.append("prospects must be objects in the Block C shape, not plain text")
        P = [p for p in P if isinstance(p, dict)]
    log = [str(x) for x in d.get("search_log", []) or []]
    queries = {re.sub(r"\s+", " ", x.split("->")[0].strip().lower()) for x in log if x.strip()}
    saturated = any("SATURATED" in x for x in log)
    need_q, floor = (10, 8) if frag in ("2-AC", "2-A", "2-C") else (MIN_Q, 12)
    if not (len(queries) >= need_q or (saturated and len(queries) >= floor)):
        problems.append(f"only {len(queries)} distinct searches logged (need {need_q}, or {floor} plus a SATURATED note)")
    if not foundation:
        if len(P) < 3 and not (d.get("low_yield") and len(P) >= 1):
            problems.append(f"{len(P)} prospects (need 3, or a stated low_yield reason with at least 1)")
        no_src = [p.get("funder", "?") for p in P if not p.get("sources")]
        if no_src:
            problems.append("prospects without sources: " + ", ".join(no_src[:5]))
        official = [p for p in P if any(not AGG.search(str(u)) for u in p.get("sources", []) or [])]
        if P and len(official) / len(P) < 0.6:
            problems.append(f"only {len(official)}/{len(P)} prospects cite an official (non-database) source")
        real = lambda p: [q for q in (p.get("eligibility_quotes") or []) if "paraphras" not in str(q).lower()]
        quoted = [p for p in P if real(p) or str(p.get("faith_rule", "")).strip()]
        if P and len(quoted) / len(P) < 0.5:
            problems.append(f"only {len(quoted)}/{len(P)} prospects carry an eligibility quote")
        if len(d.get("rejected", []) or []) < 3:
            problems.append(f"{len(d.get('rejected', []) or [])} rejected funders logged (need 3 with reasons)")
    ok = not problems
    failed += 0 if ok else 1
    results[frag] = {"pass": ok, "prospects": len(P), "searches": len(queries), "problems": problems}

if only and os.path.exists(grades_path):
    merged = json.load(open(grades_path, encoding="utf-8"))
    merged.update(results)
else:
    merged = results
json.dump(merged, open(grades_path, "w", encoding="utf-8"), indent=1)
for frag, r in results.items():
    print(("PASS " if r["pass"] else "RERUN") + f" {frag}: " + ("; ".join(r.get("problems", [])) or f"{r.get('prospects', 0)} prospects, {r.get('searches', 0)} searches"))
print(f"{failed} fragment(s) need a rerun" if failed else "all fragments pass")
sys.exit(1 if failed else 0)
