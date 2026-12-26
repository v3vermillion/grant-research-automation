#!/usr/bin/env python3
"""Step 4: read every candidate foundation's newest IRS return, free, before scoring.

Usage: python3 -I irs_check.py WORK_DIR --state ST --keywords "food,pantry,hunger"
Reads WORK_DIR/merged.json (from merge_research.py), takes every EIN its candidates carry, and runs irs_return.py on
all of them in one batch (official IRS e-file data; no tool credits; about 1 second per return after a 10-second index
pass). Writes:
  WORK_DIR/irs.json  one record per EIN (the full reader output, grants list included)
  WORK_DIR/irs.md    one row per funder: form and year, the "preselected only" box, the verdict, how to apply, and the
                     giving fit from its own grants list (grants in this state, grants matching the cause keywords)
Verdicts for a private foundation (990-PF), applied in references/compile-and-score.md:
  closed   box ticked and no application section -> Rejected, unless its own current website invites requests
  unclear  box ticked but an application section is filled in -> watch list, "contact first"
  open     box not ticked, application section filled in -> eligible; its contact, form and deadline come from here
  letter   box not ticked, no application details -> eligible by letter to the foundation; watch list unless other
           evidence supports it
A public charity (990: community foundation, United Way) has no box: its own website governs.
Tested Dec 26, 2026: 30 random 990-PFs matched the raw return text 30 of 30; known answers matched (Nehring: box
unticked, letters; Berry: box ticked with a letter-form section; S.K. Wellman: open, April 15 deadline).
"""
import json, os, re, statistics, subprocess, sys

work = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
state = sys.argv[sys.argv.index("--state") + 1].upper() if "--state" in sys.argv else ""
kw = [k.strip() for k in (sys.argv[sys.argv.index("--keywords") + 1] if "--keywords" in sys.argv else "").split(",") if k.strip()]
CAUSE = re.compile(r"\b(" + "|".join(re.escape(k) for k in kw) + r")", re.I) if kw else None

merged = json.load(open(os.path.join(work, "merged.json"), encoding="utf-8"))
groups = merged.get("groups") or merged.get("candidates") or merged
if isinstance(groups, dict):
    groups = list(groups.values())
by_ein, no_ein = {}, []
for g in groups:
    eins = [e for e in (re.sub(r"\D", "", str(v.get("ein") or "")) for v in g.get("versions", [])) if len(e) in (8, 9)]
    for e in eins:
        by_ein.setdefault(e.zfill(9), g.get("funder") or "?")
    if not eins:
        no_ein.append(g.get("funder") or "?")
if not by_ein:
    sys.exit("no EINs on any candidate: nothing to read")

p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "irs_return.py")] + list(by_ein), capture_output=True, text=True, timeout=1800)
recs = {}
for line in p.stdout.splitlines():
    try:
        d = json.loads(line); recs[d["ein"]] = d
    except ValueError:
        pass
if recs and all(d.get("unreachable") for d in recs.values()):
    # Nothing could be read: say so instead of writing a table that looks like "no returns posted yet".
    print("DATA SOURCE UNREACHABLE: apps.irs.gov (no return could be read). Follow the 'DATA SOURCE UNREACHABLE' row in SKILL.md: "
          'keep the older route and add "IRS check: unavailable" to status.md.', file=sys.stderr)
    sys.exit(2)
json.dump(recs, open(os.path.join(work, "irs.json"), "w"), indent=1)


def short(v):
    if not v:
        return "public charity: its website governs"
    return v.split(":")[0].replace("accepts requests per its return", "open").replace("box unticked, no application details", "letter")


def cell(text):
    """Text from a return, safe inside a one-line Markdown table cell."""
    return re.sub(r"\s+", " ", str(text)).replace("|", "/")


rows = []
for e, name in by_ein.items():
    d = recs.get(e, {})
    if d.get("unreachable"):
        rows.append(f"| {name} | {e} | IRS site unreachable: not checked | | use the existing route (Firecrawl, TinyFish, then Granted's copy) | | |")
        continue
    if d.get("error"):
        rows.append(f"| {name} | {e} | could not be read ({cell(d['error'])[:80]}) | | use the existing route (Firecrawl, TinyFish, then Granted's copy) | | |")
        continue
    if not d.get("found"):
        rows.append(f"| {name} | {e} | not in IRS e-file data yet | | use the existing route (Firecrawl, TinyFish, then Granted's copy) | | |")
        continue
    if not d.get("ein_matches", True):
        rows.append(f"| {name} | {e} | EIN mismatch in the return: ignore this record | | | | |")
        continue
    app = d.get("application") or []
    a = app[0] if app else {}
    how = "; ".join(x for x in [a.get("to"), a.get("address"), a.get("phone"), a.get("email"), a.get("form_and_contents"),
                               ("deadlines: " + a["deadlines"]) if a.get("deadlines") else "", ("restrictions: " + a["restrictions"]) if a.get("restrictions") else ""] if x)
    gs = d.get("grants") or []
    fit = ""
    if gs:
        ins = [g for g in gs if state and g.get("state") == state]
        cm = [g for g in gs if CAUSE and CAUSE.search(f"{g.get('to','')} {g.get('purpose','')}")]
        amts = [g["amount"] for g in gs if g.get("amount")]
        mid = f"median ${statistics.median(amts):,.0f}" if amts else "no amounts given"
        fit = (f"{len(gs)} grants, {mid}; {len(ins)} in {state or 'state'}; {len(cm)} match the cause"
               + (": " + ", ".join(f"{g['to']} ${g['amount']:,}" for g in cm[:3]) if cm else ""))
    box = {True: "ticked", False: "not ticked"}.get(d.get("preselected_only"), "n/a (990)")
    rows.append(f"| {name} | {e} | {d['form']} {d['tax_period'][:4]} | {box} | {short(d.get('verdict'))} | {cell(how)[:300]} | {cell(fit)} |")

with open(os.path.join(work, "irs.md"), "w") as fh:
    fh.write("# Newest IRS returns for every candidate with an EIN (official IRS e-file data, read free)\n\n")
    fh.write("Label these facts \"From its <year> IRS return\". A return read here supports CONFIRMED for the box and the\n"
             "application section. Apply the verdicts per references/compile-and-score.md.\n\n")
    fh.write("| Funder | EIN | Return | Preselected box | Verdict | How to apply (from the return) | Giving fit (its grants list) |\n|---|---|---|---|---|---|---|\n")
    fh.write("\n".join(rows) + "\n")
    if no_ein:
        fh.write("\n## Not checked: no EIN on the candidate\nFind the EIN (Candid search_organizations is free) and run irs_return.py on it, "
                 "or confirm on the funder's own site.\n" + "\n".join(f"- {cell(x)}" for x in no_ein) + "\n")
found = sum(1 for d in recs.values() if d.get("found"))
closed = sum(1 for d in recs.values() if (d.get("verdict") or "").startswith("closed"))
print(f"{len(by_ein)} EINs: {found} returns read, {len(no_ein)} candidates without an EIN not checked, {closed} closed (preselected only, no application) -> {work}/irs.md")
