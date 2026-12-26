#!/usr/bin/env python3
"""Funder sweep, step 1: turn Instrumentl city pages into one deduplicated list of local foundations.

Usage: python3 sweep_list.py OUT_DIR PAGE_RESULT.json [PAGE_RESULT.json ...]
Input: the files that Claude's tools save when called with _save_result_to_file, exactly as saved (no clean-up needed),
from Apify web-fetch (JSON with "actorName" and "body"; a live read), tavily_extract (JSON with
"results":[{url, title, raw_content}]) or firecrawl_scrape (JSON with "markdown" and "metadata").
A saved file often holds the JSON and then a plain-text summary line, which plain json.load() rejects with
"Extra data"; load_result() below reads the JSON and ignores the rest.
Every file either adds foundations or is named in a WARNING line that says what to do; one bad file never stops the others.
Tavily sometimes returns a cached page without the funder table: read those pages once more with the other tool.
Pages look like
  https://www.instrumentl.com/foundations/<state>/<city>/human-services
Writes OUT_DIR/funders.tsv (name, total_giving, city, source page), largest first, after dropping
names that are clearly not grantmakers for a small nonprofit (hospitals, universities, government
boards, alumni groups) and anything giving under $25,000 or over $15 million a year.
Exit 0 when at least one foundation was read, 1 when none was (the message says why).
Tested Dec 18, 2026: wealthy-suburb pages surfaced mid-size family foundations that big-city pages missed.
Tested Dec 26, 2026: 15 Apify pages read straight from their saved files, 118 foundations.
"""
import csv
import json
import os
import re
import sys

out_dir, paths = sys.argv[1], sys.argv[2:]
os.makedirs(out_dir, exist_ok=True)
ROW = re.compile(r"^\|\s*\[([^\]]+)\]\([^)]*\)\s*\|\s*\$([\d,]+)\s*\|\s*([^|]+?)\s*\|")
DROP = re.compile(r"hospital|health system|university|college|school district|board of education|workforce|chamber of commerce|"
                  r"alumni|alumnae|museum|orchestra|library|clinic|medical center|county of|city of|state of|"
                  r"federation of|housing authority|development corp|pta\b|booster", re.I)
LOW, HIGH = 25_000, 15_000_000

seen = {}


def load_result(path):
    """The JSON object in a saved tool result, or None. Ignores any text before or after it."""
    text = open(path, encoding="utf-8", errors="replace").read()
    for m in re.finditer(r"^\s*(?=\{)", text, re.M):
        try:
            data, _ = json.JSONDecoder().raw_decode(text, m.end())
        except ValueError:
            continue
        if isinstance(data, dict):
            return data
    return None


def pages(data):
    if isinstance(data, dict) and "body" in data and "actorName" in data:  # Apify web-fetch result (live page read)
        body = data["body"]
        if isinstance(body, str):
            try:
                body = json.loads(body)
            except ValueError:
                body = {}
        md = (body or {}).get("metadata", {}) or {}
        yield {"url": body.get("url", "") if body else "", "title": md.get("title", ""), "raw_content": (body or {}).get("markdown", "")}
    elif isinstance(data, dict) and "results" in data:
        for r in data["results"]:
            yield {"url": r.get("url", ""), "title": r.get("title", ""), "raw_content": r.get("raw_content", "")}
    elif isinstance(data, dict) and "markdown" in data:
        md = data.get("metadata", {}) or {}
        yield {"url": md.get("sourceURL") or md.get("url") or md.get("og:url") or "", "title": md.get("title", ""),
               "raw_content": data.get("markdown", "")}


for p in paths:
    data = load_result(p) if os.path.exists(p) else None
    found = list(pages(data)) if data else []
    if not found:
        print(f"WARNING: no page could be read from this file; fetch its city page again: {p}")
    for r in found:
        if r["url"] and "instrumentl.com/foundations" not in r["url"]:
            print(f"WARNING: not an Instrumentl city page, skipped: {r['url']}")
            continue
        # A city with no page falls back to the statewide list ("Foundations in <State>"); skip those.
        if not re.search(r"Foundations in [^|,]+, [A-Z]{2}\b", r.get("title", "") + " " + r.get("raw_content", "")[:3000]):
            print(f"WARNING: no city page (state fallback), skipped: {r['url']}")
            continue
        if not ROW.search(r.get("raw_content", "")) and "| [" not in r.get("raw_content", ""):
            print("WARNING: no funder table found; read this page once more with the other tool (Apify web-fetch or Tavily "
                  f"extract), then run this script again with the new file added: {r['url'] or r['title']}")
            continue
        for line in r.get("raw_content", "").splitlines():
            m = ROW.match(line.strip())
            if not m:
                continue
            name, giving, city = m.group(1).strip(), int(m.group(2).replace(",", "")), m.group(3).strip()
            k = re.sub(r"[^a-z0-9]", "", name.lower())
            if k in seen:
                continue
            seen[k] = {"name": name, "total_giving": giving, "city": city, "source": r["url"],
                       "dropped": "" if not DROP.search(name) and LOW <= giving <= HIGH else
                       ("not a grantmaker type" if DROP.search(name) else "outside giving range")}

rows = sorted(seen.values(), key=lambda x: -x["total_giving"])
keep = [r for r in rows if not r["dropped"]]
with open(os.path.join(out_dir, "funders.tsv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["name", "total_giving", "city", "source"])
    for r in keep:
        w.writerow([r["name"], r["total_giving"], r["city"], r["source"]])
with open(os.path.join(out_dir, "funders_dropped.tsv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["name", "total_giving", "city", "reason"])
    for r in rows:
        if r["dropped"]:
            w.writerow([r["name"], r["total_giving"], r["city"], r["dropped"]])
print(f"{len(rows)} unique foundations, {len(keep)} kept -> {os.path.join(out_dir, 'funders.tsv')}")
if not rows:
    sys.exit("No foundation was read from any file. See the WARNING lines above: fetch those pages again, or pick other cities.")
