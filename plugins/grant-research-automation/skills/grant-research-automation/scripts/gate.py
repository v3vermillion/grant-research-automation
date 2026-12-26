#!/usr/bin/env python3
"""Refuse to build deliverables until every required step has left its output behind.

Usage: python3 gate.py WORK_DIR [--mode standard|deep]
Long instructions make it easy to skip a step; this makes skipping visible. Exit 1 lists what's missing.
"""
import glob
import json
import os
import subprocess
import sys

work = sys.argv[1]
mode = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else "standard"
here = os.path.dirname(os.path.abspath(__file__))
missing = []


def need(path, label, min_bytes=50):
    p = os.path.join(work, path)
    if not os.path.exists(p) or os.path.getsize(p) < min_bytes:
        missing.append(f"{label} ({path})")


need("status.md", "progress log")
sp = os.path.join(work, "status.md")
if os.path.exists(sp) and not any(l.strip().startswith("Tools:") for l in open(sp, encoding="utf-8")):
    missing.append("tool check not recorded: add the 'Tools:' line to status.md (Step 1, tool check)")
need("intake.md", "intake with benefit verdict")
irs_off = os.path.exists(sp) and any("IRS check: unavailable" in l for l in open(sp, encoding="utf-8"))
if not irs_off:
    need("irs.md", "IRS return check of every candidate (scripts/irs_check.py), or 'IRS check: unavailable' in status.md")
need("factsheet.md", "final fact sheet (Block A)")
frags = glob.glob(os.path.join(work, "research", "3-*.json"))
want = 7 if mode == "deep" else 5
if len(frags) < want:
    missing.append(f"research fragments: {len(frags)} of {want}")
need("sweep/screened.md", "funder sweep screening")
need("grades.json", "fragment grades")
if os.path.exists(os.path.join(work, "grades.json")):
    g = json.load(open(os.path.join(work, "grades.json")))
    still = [k for k, v in g.items() if not v.get("pass") and not os.path.exists(os.path.join(work, "research", f"{k}.rerun-done"))]
    if still:
        missing.append("fragments failed grading with no rerun recorded: " + ", ".join(still)
                       + " (rerun once, then touch research/<id>.rerun-done)")
need("candidates.md", "merged candidates")
need("shortlist.md", "scored shortlist")
v = glob.glob(os.path.join(work, "verify", "V*.json"))
if len(v) < 3:
    missing.append(f"verification files: {len(v)} of 3")
need("review.json", "final review (audit + skeptic)")
need("data.json", "data.json")
if os.path.exists(os.path.join(work, "data.json")):
    r = subprocess.run([sys.executable, os.path.join(here, "validate_data.py"), os.path.join(work, "data.json")],
                       capture_output=True, text=True)
    if r.returncode != 0:
        missing.append("validate_data.py fails:\n    " + r.stdout.strip().replace("\n", "\n    "))

if missing:
    print("GATE CLOSED. Missing or failing:")
    for m in missing:
        print("  -", m)
    sys.exit(1)
print("GATE OPEN: all steps present; build the deliverables.")
