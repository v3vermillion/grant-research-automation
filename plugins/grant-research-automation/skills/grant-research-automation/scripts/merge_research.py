#!/usr/bin/env python3
"""Merge the research fragment files into one candidate list, so compiling doesn't depend on memory.

Usage: python3 merge_research.py WORK_DIR
Reads WORK_DIR/research/*.json (the Block C shape) and writes:
Groups by funder AND program, so an invitation-only program never hides an open one at the same funder
(a bank's invitation-only grants vs its open sponsorships). An entry with no program joins its funder's only named program.
Two funders with near-identical names but different EINs stay apart ("Johnson Family Foundation" and "Johnson Charitable
Trust"), each labeled with its EIN. An entry that a fragment wrote as plain text instead of an object is kept, not fatal.
Collects peer grants (the "peer_grants" lists, plus any dollar amount a rejected note gives for a candidate
funder), so a figure seen once in any fragment reaches the candidate it belongs to.
  WORK_DIR/merged.json     every funder grouped across fragments, plus partners, rejected, corrections
  WORK_DIR/candidates.md   a compact table to read while scoring, with conflicts listed first
"""
import glob
import json
import os
import re
import sys

work = sys.argv[1]
STOP = {"the", "inc", "foundation", "fund", "family", "trust", "of", "and", "co", "company", "corp", "corporation",
        "charitable", "program", "grants", "grant", "community", "&"}


KIND = {"family", "community", "trust"}  # words that often separate two funders with the same surname or town


def key(name):
    words = re.findall(r"[a-z0-9]+", (name or "").lower())
    core = [w for w in words if w not in STOP]
    return " ".join(core or words)


def base_key(name):
    """Funder part of a name like "Smith Family Fund (Community Foundation)" or "X – Q1 grants"."""
    return key(re.split(r"\s+[–—-]\s+|\s*\(|:", name or "")[0])


def pkey(p):
    """Program key. Keeps words like "community" ("Community Grants" can be a real program name);
    a generic label such as "Grants" counts as no program."""
    words = [w for w in re.findall(r"[a-z0-9]+", (p.get("program") or "").lower()) if w not in {"the", "of", "and", "program", "programs"}]
    if not words or set(words) <= {"grant", "grants", "fund", "funding", "general"}:
        return ""
    k = " ".join(words)
    return "" if k == " ".join(re.findall(r"[a-z0-9]+", (p.get("funder") or "").lower())) else k


def ein_of(p):
    e = re.sub(r"\D", "", str(p.get("ein") or ""))
    return e.zfill(9) if len(e) in (8, 9) else ""


def full_name(name):
    """The whole name in lower case, without punctuation or "the"/"inc"."""
    return " ".join(w for w in re.findall(r"[a-z0-9]+", (name or "").lower()) if w not in {"the", "inc"})


def objects(d, field, text_key):
    """The list at d[field] as objects: a missing or null list is empty, and a plain string becomes {text_key: string}."""
    value = d.get(field) or []
    out = []
    for x in value if isinstance(value, list) else [value]:
        if isinstance(x, dict):
            out.append(x)
        elif str(x or "").strip():
            print(f"WARNING: {frag}: a '{field}' entry is plain text, not an object: {str(x)[:80]}")
            out.append({text_key: str(x)})
    return out


groups, partners, rejected, corrections, files, existing, peers = {}, [], [], [], [], {}, []
for path in sorted(glob.glob(os.path.join(work, "research", "*.json"))):
    frag = os.path.splitext(os.path.basename(path))[0]
    try:
        d = json.load(open(path, encoding="utf-8"))
    except Exception as e:  # keep going; report the broken file
        print(f"WARNING: could not read {path}: {e}")
        continue
    if not isinstance(d, dict):
        print(f"WARNING: {path} holds a {type(d).__name__}, not the Block C object; skipped")
        continue
    files.append(frag)
    for p in objects(d, "prospects", "funder"):
        k = key(p.get("funder")) + "|" + pkey(p)
        label = (p.get("funder") or "?") + (f" – {p['program']}" if pkey(p) else "")
        g = groups.setdefault(k, {"funder": label, "fkey": key(p.get("funder")), "found_in": [], "versions": [],
                                  "peer_grants": []})
        g["found_in"].append(frag)
        g["versions"].append(p)
    for x in objects(d, "peer_grants", "grantee"):
        peers.append({**x, "found_in": frag})
    for x in objects(d, "partners", "who"):
        partners.append({**x, "found_in": frag})
    for x in objects(d, "rejected", "funder"):
        rejected.append({**x, "found_in": frag, "key": key(x.get("funder")), "pkey": pkey(x)})
    for x in d.get("fact_corrections") or []:
        corrections.append({"found_in": frag, "correction": x})
    if "existing_funders" in d:
        for x in d["existing_funders"] or []:
            who = x if isinstance(x, str) else x.get("funder") or x.get("who") or x.get("name") or ""
            partners.append({"who": who, "found_in": frag, "why": "already funds the organization"})
            if who:
                existing[key(who)] = who

sweep_file = os.path.join(work, "sweep", "screened.json")
if os.path.exists(sweep_file):
    files.append("sweep")
    for s in json.load(open(sweep_file, encoding="utf-8")):
        if not s.get("survivor"):
            continue
        k = key(s["name"]) + "|"
        g = groups.setdefault(k, {"funder": s["name"], "fkey": key(s["name"]), "found_in": [], "versions": [],
                                  "peer_grants": []})
        g["found_in"].append("sweep")
        g["versions"].append({"funder": s["name"], "type": "Foundation", "confidence": "Unverified",
                              "paperwork_flags": "; ".join(s.get("why", [])), "contact": s.get("phone", ""),
                              "application_url": s.get("website", ""), "ein": s.get("ein", ""),
                              "notes": f"sweep score {s.get('score')}"})

# Funders of similar groups nearby (scripts/peer_funders.py): leads with peer-grant evidence, already screened on
# their newest IRS return. Each still goes through scoring and verification like any sweep survivor.
peers_file = os.path.join(work, "sweep", "peers.json")
if os.path.exists(peers_file):
    files.append("peers")
    for f in json.load(open(peers_file, encoding="utf-8")).get("funders", []):
        k = key(f["name"]) + "|"
        g = groups.setdefault(k, {"funder": f["name"], "fkey": key(f["name"]), "found_in": [], "versions": [],
                                  "peer_grants": []})
        g["found_in"].append("peers")
        irs = f.get("irs") or {}
        app = (irs.get("application") or [{}])[0] if irs.get("application") else {}
        g["versions"].append({"funder": f["name"], "type": "Foundation", "confidence": "Unverified", "ein": f.get("ein", ""),
                              "evidence_similar_grants": "; ".join(f"{x['peer']} ({x['peer_city']}): ${x['amount']:,.0f} ({x['year']})" for x in f.get("grants", [])[:5]),
                              "contact": " ".join(x for x in [app.get("to", ""), app.get("address", ""), app.get("phone", "")] if x),
                              "how_to_apply": app.get("form_and_contents", ""), "next_deadline": app.get("deadlines", ""),
                              "paperwork_flags": f.get("note", ""),
                              "notes": f"funds {f.get('peers_funded')} similar nearby groups; IRS {irs.get('form','?')} {str(irs.get('tax_period') or '')[:4]}: {irs.get('verdict') or 'public charity or not yet in IRS e-file data'}",
                              "sources": [f.get("source", "")]})
        for x in f.get("grants", []):
            peers.append({"funder": f["name"], "grantee": f"{x['peer']} ({x['peer_city']})", "amount": f"${x['amount']:,.0f}",
                          "year": x["year"], "source": f.get("source", ""), "found_in": "peers"})

# Funders whose names differ only in words like "family" or "trust" share a key. Different EINs mean different funders, so
# each EIN gets its own group; an entry with no EIN follows the one whose full name it matches, else it stays by itself.
conflicts = []
for k in list(groups):
    g = groups[k]
    eins = sorted({ein_of(v) for v in g["versions"]} - {""})
    if len(eins) < 2:
        continue
    del groups[k]
    names = {e: {full_name(v.get("funder")) for v in g["versions"] if ein_of(v) == e} for e in eins}
    for frag, v in zip(g["found_in"], g["versions"]):
        match = [e for e in eins if full_name(v.get("funder")) in names[e]]
        e = ein_of(v) or (match[0] if len(match) == 1 else "")
        program = f" – {v['program']}" if pkey(v) else ""
        s = groups.setdefault(f"{k}#{e}", {"funder": f"{v.get('funder') or '?'} ({'EIN ' + e if e else 'no EIN given'}){program}",
                                           "fkey": g["fkey"], "found_in": [], "versions": [], "peer_grants": [], "split": True})
        s["found_in"].append(frag)
        s["versions"].append(v)
    conflicts.append({"funder": g["funder"], "field": "ein", "values": eins,
                      "issue": "near-identical names with different EINs: kept apart as different funders. If one EIN is a typo, treat them as one"})


def same_ein(a, b):
    """False only when both groups name an EIN and the EINs differ."""
    x, y = ({ein_of(v) for v in g["versions"]} - {""} for g in (a, b))
    return not x or not y or bool(x & y)


# An entry with no program joins its funder's only named program
for k in [k for k in groups if k.endswith("|")]:
    named = [j for j in groups if j != k and groups[j]["fkey"] == groups[k]["fkey"]]
    if len(named) == 1 and same_ein(groups[named[0]], groups[k]):
        tgt, src = groups[named[0]], groups.pop(k)
        tgt["found_in"] += src["found_in"]
        tgt["versions"] += src["versions"]

# Peer grants: listed ones, plus dollar amounts that rejected notes give for a candidate funder
words = lambda s: set(re.findall(r"[a-z0-9]+", str(s).lower()))
for g in groups.values():
    bk = set(base_key(g["funder"]).split())
    for x in peers:
        if g.get("split") and full_name(x.get("funder")) not in {full_name(v.get("funder")) for v in g["versions"]}:
            continue  # the grant names the other funder of this name
        if bk and bk <= words(x.get("funder")):
            g["peer_grants"].append(f"{x.get('grantee')}: {x.get('amount')} ({x.get('year')}) [{x['found_in']}]")
    for r in rejected:
        note = f"{r.get('funder', '')} {r.get('reason', '')}"
        if "$" in note and bk and bk <= words(r.get("reason", "")) and not bk <= words(r.get("funder")):
            g["peer_grants"].append(f"from a rejected note in {r['found_in']}: {r.get('funder')}: {r.get('reason')}")

for k, g in groups.items():
    if g["fkey"] in existing:
        conflicts.append({"funder": g["funder"], "found_in": g["found_in"],
                          "issue": f"already funds the organization ({existing[g['fkey']]}): list as a partner to ask again, not a new prospect"})
for r in rejected:
    for g in groups.values():
        if g["fkey"] != r["key"]:
            continue
        gp = pkey({"program": g["funder"].split(" – ", 1)[1]}) if " – " in g["funder"] else ""
        if r["pkey"] and gp and r["pkey"] != gp:
            continue
        c = {"funder": g["funder"], "kept_by": g["found_in"], "rejected_by": r["found_in"], "reason": r.get("reason", "")}
        if not r["pkey"] and sum(1 for h in groups.values() if h["fkey"] == r["key"]) > 1:
            c["note"] = "the rejection names no program; it may concern a different program of this funder"
        conflicts.append(c)
for g in groups.values():
    names = sorted({v.get("funder") for v in g["versions"] if v.get("funder")})
    kinds = {tuple(sorted(KIND & set(full_name(n).split()))) for n in names}
    if len(kinds) > 1 and not any(ein_of(v) for v in g["versions"]):
        conflicts.append({"funder": g["funder"], "field": "name", "values": names,
                          "issue": "grouped as one funder, with no EIN to prove it: check they are the same"})
    vals = {v.get("next_deadline", "") for v in g["versions"] if v.get("next_deadline")}
    if len(vals) > 1:
        conflicts.append({"funder": g["funder"], "field": "next_deadline", "values": sorted(vals)})
    amts = {v.get("amount_range", "") for v in g["versions"] if v.get("amount_range")}
    if len(amts) > 1:
        conflicts.append({"funder": g["funder"], "field": "amount_range", "values": sorted(amts)})

out = {"fragments": files, "candidates": list(groups.values()), "partners": partners,
       "rejected": rejected, "fact_corrections": corrections, "conflicts": conflicts}
json.dump(out, open(os.path.join(work, "merged.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def cell(s, n=70):
    s = re.sub(r"\s+", " ", str(s or "")).replace("|", "/")
    return s if len(s) <= n else s[: n - 1] + "…"


lines = [f"# Candidates ({len(groups)} funders from {len(files)} fragments)", ""]
if conflicts:
    lines += ["## Conflicts to resolve first", ""]
    for c in conflicts:
        lines.append("- " + cell(json.dumps(c, ensure_ascii=False), 300))
    lines.append("")
pg = [g for g in groups.values() if g["peer_grants"]]
if pg:
    lines += ["## Peer grants seen (use them for amounts and \"similar groups funded\")", ""]
    for g in pg:
        lines.append(f"- {g['funder']}: " + " · ".join(cell(x, 160) for x in g["peer_grants"][:6]))
    lines.append("")
lines += ["## Candidates", "", "| Funder | Found in | Type | Amount | Next date | Status | Effort | Confidence | Flags |",
          "|---|---|---|---|---|---|---|---|---|"]
for g in sorted(groups.values(), key=lambda g: -len(g["found_in"])):
    v = g["versions"][0]
    lines.append("| " + " | ".join([cell(g["funder"], 45), ",".join(g["found_in"]), cell(v.get("type"), 12),
                                        cell(v.get("amount_range") or v.get("typical_amount"), 35), cell(v.get("next_deadline"), 35),
                                        cell(v.get("date_status"), 12), cell(v.get("effort"), 8), cell(v.get("confidence"), 10),
                                        cell(v.get("paperwork_flags"), 60)]) + " |")
lines += ["", f"Partners noted: {len(partners)} · Rejected: {len(rejected)} · Fact corrections: {len(corrections)}",
          "Full details for every version are in merged.json."]
open(os.path.join(work, "candidates.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print(f"{len(groups)} candidates, {len(conflicts)} conflicts, {len(partners)} partner notes, {len(rejected)} rejected "
      f"-> {os.path.join(work, 'candidates.md')}")
