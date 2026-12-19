#!/usr/bin/env python3
"""Funder sweep, step 2: score screened foundations from their saved Granted profiles.

Usage: python3 sweep_screen.py SWEEP_DIR --keywords "<this organization's cause keywords, comma-separated>"
Reads every SWEEP_DIR/manifest*.tsv (one per sweep agent, so agents never write the same file) with columns:
  name, ein, candid_accepts (true/false/unknown), granted_file (path to a saved get_funder result, or empty)
Writes SWEEP_DIR/screened.md (ranked table with reasons) and SWEEP_DIR/screened.json.

Scoring (higher is better), from the Granted profile text:
  +3 a recent grant mentions one of this organization's cause keywords (required; from intake.md)
  +1 a recent grant or the mission mentions basic needs, families, poverty, emergency or human services
  +2 an "Application Info" section is present (the foundation publishes how to apply)
  +2 Candid says it accepts applications;  -1 if Candid says it does not (Candid's flag is often wrong:
     it alone once sank a foundation whose own IRS return shows it accepts requests)
  +1 smallest recent grant is $10,000 or less (realistic for a small nonprofit)
  -5 text says preselected only / no unsolicited requests / by invitation
Survivors (score >= 3) go to the compile step; their Part XV is confirmed later on the IRS return.
"""
import csv
import json
import os
import re
import sys

sweep = sys.argv[1]
if "--keywords" not in sys.argv:
    sys.exit("pass --keywords with this organization's cause keywords (from intake.md), e.g. --keywords \"youth,mentoring,after-school\"")
kw = sys.argv[sys.argv.index("--keywords") + 1]
CAUSE = re.compile(r"\b(" + "|".join(re.escape(k.strip()) for k in kw.split(",") if k.strip()) + r")", re.I)
NEEDS = re.compile(r"basic needs|families|poverty|emergency|human services|homeless|shelter|low[- ]income", re.I)
NO = re.compile(r"pre-?selected|unsolicited (requests|proposals|applications) (are )?not|does not accept unsolicited|by invitation only|invitation[- ]only", re.I)
AMT = re.compile(r"—\s*\$([\d.]+)\s*([KM]?)\b")

import glob

rows, manifest = [], []
for mf in sorted(glob.glob(os.path.join(sweep, "manifest*.tsv"))):
    with open(mf, encoding="utf-8") as f:
        manifest += list(csv.DictReader(f, delimiter="\t"))
seen_eins, seen_names = set(), set()
for m in manifest:
    ein = re.sub(r"\D", "", m.get("ein") or "")
    nm = " ".join(w for w in re.findall(r"[a-z0-9]+", (m.get("name") or "").lower())
                  if w not in {"the", "inc", "foundation", "fund", "family", "trust", "of", "and"})
    if (ein and ein in seen_eins) or (not ein and nm in seen_names):
        continue
    if ein:
        seen_eins.add(ein)
    seen_names.add(nm)
    if True:
        text = ""
        if m.get("granted_file") and os.path.exists(m["granted_file"]):
            text = open(m["granted_file"], encoding="utf-8", errors="ignore").read()
        score, why = 0, []
        grants = re.findall(r"^- .+? — \$.+$", text, re.M)
        cause_hits = [g for g in grants if CAUSE.search(g)]
        if cause_hits:
            score += 3
            why.append(f"{len(cause_hits)} recent grant(s) match cause: " + "; ".join(g[2:90] for g in cause_hits[:2]))
        if any(NEEDS.search(g) for g in grants) or re.search(r"## Mission[\s\S]{0,600}?(" + NEEDS.pattern + ")", text, re.I):
            score += 1
            why.append("basic-needs giving or mission")
        if "## Application Info" in text:
            score += 2
            info = re.search(r"## Application Info\s+([\s\S]*?)(\n## |\Z)", text)
            why.append("publishes how to apply: " + re.sub(r"\s+", " ", info.group(1))[:140] if info else "publishes how to apply")
        acc = (m.get("candid_accepts") or "unknown").strip().lower()
        if acc == "true":
            score += 2
            why.append("Candid: accepts applications")
        elif acc == "false":
            score -= 1
            why.append("Candid: does not accept applications")
        amounts = []
        for num, unit in AMT.findall(text):
            v = float(num) * (1000 if unit == "K" else 1_000_000 if unit == "M" else 1)
            amounts.append(v)
        if amounts and min(amounts) <= 10_000:
            score += 1
            why.append(f"smallest recent grant ${min(amounts):,.0f}")
        if NO.search(text):
            score -= 5
            why.append("says preselected / invitation only")
        if not text:
            why.append("no Granted profile (resolve EIN or screen by hand)")
        phone = re.search(r"\*\*Phone:\*\*\s*(.+)", text)
        site = re.search(r"\*\*Website:\*\*\s*(\S+)", text)
        rows.append({"name": m["name"], "ein": m.get("ein", ""), "score": score, "why": why,
                     "website": site.group(1) if site else "", "phone": phone.group(1).strip() if phone else "",
                     "survivor": score >= 3})

rows.sort(key=lambda r: -r["score"])
json.dump(rows, open(os.path.join(sweep, "screened.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
lines = ["# Sweep screening", "", f"{sum(r['survivor'] for r in rows)} of {len(rows)} foundations scored 3 or more.", "",
         "| Score | Foundation | EIN | Website | Why |", "|---|---|---|---|---|"]
for r in rows:
    lines.append(f"| {r['score']} | {r['name']} | {r['ein']} | {r['website'] or 'none (needs IRS Part XV)'} | {'; '.join(r['why'])[:300]} |")
open(os.path.join(sweep, "screened.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print(f"{len(rows)} screened, {sum(r['survivor'] for r in rows)} survivors -> {os.path.join(sweep, 'screened.md')}")
