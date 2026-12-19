#!/usr/bin/env python3
"""Print every web address in data.json, one per line, with the funder it belongs to and whether it still needs checking.

Usage: python3 list_links.py data.json [VERIFY_DIR]
VERIFY_DIR defaults to the verify/ folder next to data.json.
Output columns (tab-separated): label, url, status
  status "opened in Step 5": a Step 5 verifier quoted this exact page for this same funder (CONFIRMED or
                             CORRECTED, with a quote), so it opened and named the funder earlier in this run.
  status "check":            nobody has opened it for this funder yet. The final reviewer opens these.
Exact URL plus same funder is required, so a link copied into the wrong row or mistyped is still checked.
"""
import glob
import json
import os
import re
import sys

D = json.load(open(sys.argv[1], encoding="utf-8"))
vdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "verify")
STOP = {"the", "inc", "foundation", "fund", "family", "trust", "of", "and", "co", "company", "corp", "corporation",
        "charitable", "program", "grants", "grant", "community", "&"}
URL = re.compile(r"https?://[^\s)\]>\"']+")


def key(name):
    words = re.findall(r"[a-z0-9]+", (name or "").lower())
    core = [w for w in words if w not in STOP]
    return " ".join(core or words)


def keys(name):
    """The full name and the funder part before a program suffix ("X Foundation – Q1 hunger grants")."""
    base = re.split(r"\s+[–—-]\s+|\s*\(|:", name or "")[0]
    return {key(name), key(base)}


def norm(url):
    return url.rstrip(".,;/").lower()


opened = set()
for f in glob.glob(os.path.join(vdir, "V*.json")):
    try:
        v = json.load(open(f, encoding="utf-8"))
    except Exception:
        continue
    for c in v.get("claims", []):
        if str(c.get("status", "")).upper().startswith(("CONFIRMED", "CORRECTED")) and c.get("quote") and c.get("url"):
            for k in keys(c.get("funder")):
                opened.add((k, norm(c["url"])))

seen, counts = set(), {"opened in Step 5": 0, "check": 0}


def emit(label, url, funder):
    url = url.rstrip(".,;")
    if url in seen:
        return
    seen.add(url)
    status = "opened in Step 5" if any((k, norm(url)) in opened for k in keys(funder)) else "check"
    counts[status] += 1
    print(f"{label}\t{url}\t{status}")


for p in D.get("prospects", []):
    if p.get("link"):
        emit(p["name"], p["link"], p["name"])
    for f in ("how", "contact", "watch"):
        for u in URL.findall(str(p.get(f, ""))):
            emit(p["name"], u, p["name"])
for section in ("partners", "extras", "watch", "checklist"):
    for row in D.get(section, []):
        for v in row:
            for u in URL.findall(str(v)):
                emit(f"{section}: {row[0]}", u, row[0])
for blk in D.get("kit_texts", []):
    for u in URL.findall(blk.get("text", "")):
        emit(f"kit: {blk.get('heading', '')}", u, "")
print(f"# {len(seen)} links: {counts['check']} to check, {counts['opened in Step 5']} already opened in Step 5",
      file=sys.stderr)
