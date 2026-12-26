#!/usr/bin/env python3
"""Check data.json before building. Exits 1 if anything blocks delivery.

Usage: python3 validate_data.py data.json [--forbid "Full Name" --forbid "other@email.com"]
Blocking problems: missing fields, prospects without an official link or "Verified" label (the "sure" field),
a top-5 prospect that rests only on grant databases, any firm date (opening and closing alike) without the funder's own
quote of it, calendar entries with an unknown date type, rows with missing cells, placeholder text left in prospects, a prospect that requires an
audit when org.has_audit is false, and any
--forbid string (for example the sender's real name when the gift is anonymous).
"""
import json
import re
import sys

args = sys.argv[1:]
path = args[0]
forbid = [args[i + 1] for i, a in enumerate(args) if a == "--forbid" and i + 1 < len(args)]
D = json.load(open(path, encoding="utf-8"))
errors, warnings = [], []
FIRM_DATE = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s+(20\d\d))?", re.I)
SOFT = re.compile(r"not published|not posted|expected|usually|typically|last was|last round|about|around|approximately|"
                  r"rolling|any ?time|estimated|likely|unconfirmed|older|no deadline|tbd", re.I)

MONTH_NO = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def firm_dates(text):
    """The dates in a "next" cell that are stated as fact, so each one must be in the funder's quote.

    A date is not firm when its own clause hedges it ("usually opens Mar 1", "Mon, Mar 1, 2027 (expected)") or is about an
    earlier year ("(2026 round: Apr 1 – May 15)"). A hedge in another clause excuses only dates that give no year, so
    "closes Mon, Mar 1, 2027; decisions usually take six weeks" still needs a quote for March 1.
    """
    plan = int(D.get("plan_year", 0) or 0)
    firm = []
    for m in FIRM_DATE.finditer(text):
        start = max(text.rfind(c, 0, m.start()) for c in ";()") + 1
        ends = [i for i in (text.find(c, m.end()) for c in ";()") if i >= 0]
        clause = text[start:min(ends)] if ends else text[start:]
        hedge = re.match(r"\s*\(([^)]*)\)", text[min(ends):]) if ends else None
        if hedge and not FIRM_DATE.search(hedge.group(1)) and re.match(r"\s*(expected|estimated|unconfirmed|likely|approx|based on|not confirmed|tbd|older|from (?:an? |its |the )?(?:older|last year))", hedge.group(1), re.I):
            continue
        clause_years = [int(y) for y in re.findall(r"\b(20\d\d)\b", clause)]
        if SOFT.search(clause) or (clause_years and plan and max(clause_years) < plan - 1):
            continue
        if not m.group(3) and (SOFT.search(text) or (clause_years and plan and max(clause_years) < plan)):
            continue
        firm.append(m)
    return firm


for key in ["org", "plan_year", "prepared", "what_this_is", "prospects", "calendar", "checklist"]:
    if key not in D or D[key] in (None, "", []):
        errors.append(f"missing top-level field: {key}")
for key in ["name"]:
    if not D.get("org", {}).get(key):
        errors.append(f"missing org.{key}")

REQ = ["name", "type", "amount", "next", "how", "effort", "watch", "similar", "contact", "sure", "link"]
P = D.get("prospects", [])
if not 5 <= len(P) <= 15:
    warnings.append(f"{len(P)} prospects; aim for 8-15 strong ones (at least 5)")
for i, p in enumerate(P, 1):
    for k in REQ:
        if not str(p.get(k, "")).strip():
            errors.append(f"prospect {i} ({p.get('name', '?')}): empty '{k}'")
    if p.get("link") and not str(p["link"]).startswith("http"):
        errors.append(f"prospect {i}: link is not a full URL")
    if i <= 5:
        for k in ["why", "first"]:
            if not str(p.get(k, "")).strip():
                errors.append(f"top-5 prospect {i}: empty '{k}'")
        sure = str(p.get("sure", "")).strip()
        if not re.match(r"(Confirmed on|Partly confirmed)", sure):
            errors.append(f"top-5 prospect {i} ({p.get('name', '?')}): 'Verified' (sure) is '{sure[:60]}'. The top 5 must be "
                          "confirmed on the funder's own site or on its IRS return read in this run; move it below the "
                          "confirmed prospects")
    # Every firm date needs the funder's own words, read live (WebFetch), containing that date
    nxt = str(p.get("next", ""))
    q = str(p.get("next_quote", "")).strip()
    ql = q.lower()
    years = set(re.findall(r"\b(20\d\d)\b", q))
    for m in firm_dates(nxt):
        mon, day, yr = m.group(1)[:3].lower(), str(int(m.group(2))), m.group(3)
        numeric = re.search(rf"(?<!\d)0?{MONTH_NO[mon]}/0?{day}(?!\d)", ql) is not None
        has_mon = numeric or re.search(r"\b" + mon, ql) is not None
        has_day = numeric or re.search(r"(?<!\d)0?" + day + r"(st|nd|rd|th)?\b", ql) is not None
        if not q:
            errors.append(f"prospect {i} ({p.get('name', '?')}): firm date '{m.group(0)}' has no next_quote. Quote the funder's "
                          "own words with that date (read live with WebFetch), or relabel it 'Expected' / 'Not published; last was ...'")
        elif not (has_mon and has_day) or (yr and years and yr not in years):
            errors.append(f"prospect {i} ({p.get('name', '?')}): next_quote doesn't contain '{m.group(0)}'. Re-read the page "
                          "live and fix the date or relabel it")
        elif yr and not years and not re.search(r"each year|every year|recurring|annual|then |second round|and (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", nxt, re.I):
            warnings.append(f"prospect {i}: the quote gives '{m.group(0)}' without a year; say it repeats each year")
    blob = " ".join(str(p.get(k, "")) for k in REQ + ["why", "first"])
    if re.search(r"\b(TBD|TODO|XXX)\b|\[[A-Z][a-z]+\]", blob):
        errors.append(f"prospect {i}: placeholder text left in")
    if re.search(r"\b(likely|probably|usually|about)\b", str(p.get("next", "")), re.I) and "not published" not in str(p.get("next", "")).lower():
        warnings.append(f"prospect {i}: next date sounds estimated; make sure the calendar marks it Expected")

# ---- a funder that requires an audit the organization lacks belongs on the watch list (compile-and-score.md, section 2)
AUDIT = re.compile(r"\baudit(?:ed|s)?\b", re.I)
NEED = re.compile(r"\b(requires?|required|must|needs?|asks? for|calls? for|wants?|insists?)\b", re.I)
ALT = re.compile(r"\b(no audit|not required|isn't required|is not required|doesn't (?:require|need|ask)|"
                 r"does not (?:require|need|ask)|without an audit|instead of|in place of|stands? in for|or other|"
                 r"or the most recent|or a (?:financial |CPA )?review|reviewed|unaudited|if (?:no|an) audit|"
                 r"if not available|if available|alternative|optional|only (?:for|if|when|above|over)|over \$|"
                 r"above \$|or more|exempt|waive[sd]?|accepts?)\b", re.I)
has_audit = D.get("org", {}).get("has_audit")
if has_audit is None:
    warnings.append("org.has_audit is not set. Set it from the fact sheet (true only if audited financials are "
                    "confirmed) so the audit check runs")
elif has_audit is False:
    for i, p in enumerate(P, 1):
        for s in re.split(r"(?<=[.;!?])\s+", f"{p.get('how', '')} {p.get('watch', '')}"):
            if AUDIT.search(s) and NEED.search(s) and not ALT.search(s):
                errors.append(f"prospect {i} ({p.get('name', '?')}): says the funder requires an audit, and the "
                              f"organization has none: '{s.strip()[:100]}'. Move it to the watch list with an ask-first "
                              "email (compile-and-score.md, section 2). If the funder's own words name an alternative "
                              "(for example 'or the most recent financial statement'), quote that alternative instead")
                break

# ---- every row must have the cells the builders print, so a gap is named here instead of crashing a builder later
for section, cells in {"partners": "who, what to ask, why, contact", "extras": "program, what, when, how",
                       "watch": "funder, why not now, when to look again", "checklist": "item, who asks, where to get it"}.items():
    for n, row in enumerate(D.get(section) or [], 1):
        want = len(cells.split(", "))
        if not isinstance(row, list) or len(row) != want:
            errors.append(f"{section} row {n}: needs {want} cells ({cells})")
for n, blk in enumerate(D.get("kit_texts") or [], 1):
    for k in ("heading", "text"):
        if not str(blk.get(k) or "").strip():
            errors.append(f"kit text {n}: empty '{k}'")

types = {"Published", "Expected", "Suggested", "Rolling"}
for n, e in enumerate(D.get("calendar", []), 1):
    for k in ("when", "who", "what"):
        if not str(e.get(k) or "").strip():
            errors.append(f"calendar row {n} ({e.get('when') or e.get('who') or '?'}): empty '{k}'")
    if e.get("type") not in types:
        errors.append(f"calendar '{e.get('when')}' has date type '{e.get('type')}' (use {sorted(types)})")
if not any(e.get("near_term") for e in D.get("calendar", [])):
    warnings.append("no calendar entries marked near_term; the one-pager's two-month table will be empty")

# ---- weekday check: every "Mon, Jan 11[, 2027]" or "Monday, January 11" must be the right weekday
import datetime as _dt

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DATE_RE = re.compile(r"\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*\.?,?\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})(?:,?\s+(\d{4}))?")
year = int(D.get("plan_year", 0) or 0)


def check_dates(label, text):
    for m in DATE_RE.finditer(str(text)):
        wd, mon, day = m.group(1).lower()[:3], MONTHS[m.group(2).lower()[:3]], int(m.group(3))
        years = [int(m.group(4))] if m.group(4) else [y for y in (year, year - 1) if y]
        ok = False
        for y in years:
            try:
                ok = ok or DAYS[_dt.date(y, mon, day).weekday()] == wd
            except ValueError:
                pass
        if not ok:
            errors.append(f"{label}: '{m.group(0)}' has the wrong weekday (or an impossible date)")


for i, p in enumerate(P, 1):
    for k in ("next", "how", "watch", "first"):
        check_dates(f"prospect {i} {k}", p.get(k, ""))
for e in D.get("calendar", []):
    check_dates(f"calendar '{e.get('when')}'", f"{e.get('when', '')} {e.get('what', '')}")
if D.get("urgent"):
    check_dates("urgent box", f"{D['urgent'].get('text', '')} {D['urgent'].get('pdf_text', '')}")
for blk in D.get("kit_texts", []):
    check_dates(f"kit text '{blk.get('heading')}'", f"{blk.get('heading', '')} {blk.get('text', '')}")

# ---- the email must agree with the files
email = D.get("email") or {}
body = f"{email.get('subject', '')} {email.get('body', '')}"
if email:
    check_dates("email", body)
    for m in re.finditer(r"\ball (\d+)\b", body):
        if int(m.group(1)) != len(P):
            errors.append(f"email says 'all {m.group(1)}' but there are {len(P)} prospects")
    if D.get("urgent"):
        for m in re.finditer(r"(January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}",
                             D["urgent"].get("text", "")):
            if m.group(0) not in body:
                warnings.append(f"urgent date '{m.group(0)}' is not mentioned in the email")
    if not email.get("to"):
        warnings.append("email has no 'to' address")
    if "[" in body:
        warnings.append("email still contains a [placeholder]")

text = json.dumps(D, ensure_ascii=False)
for f in forbid:
    if f and f.lower() in text.lower():
        errors.append(f"forbidden string found in data: {f!r}")

for row in D.get("partners", []):
    if len(row) < 3 or not str(row[2]).strip():
        warnings.append(f"partner '{row[0] if row else '?'}' has no \"why\"; name its tie to the organization, or start with "
                        "\"No tie found yet\" (see Partners in compile-and-score.md)")

for w in warnings:
    print("WARNING:", w)
for e in errors:
    print("ERROR:", e)
print("OK" if not errors else f"{len(errors)} error(s)")
sys.exit(1 if errors else 0)
