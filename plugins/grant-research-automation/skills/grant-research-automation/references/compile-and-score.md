# Step 4: Compile, judge and score

Work from the JSON files in `<WORK>/research/`. Write the result to `<WORK>/shortlist.md`. That file is also what the verification briefs quote.

## 1. Merge
- Fragments that failed grading must have had their one rerun first (`grade_fragment.py`, rerun brief, `.rerun-done`).
- Run `scripts/merge_research.py <WORK>`. It groups funders across fragments and lists conflicts first: a funder kept by one fragment but rejected by another, and funders with differing dates or amounts. It writes `candidates.md` (read this) and `merged.json` (open it only for details).
- It keeps two funders with near-identical names apart when their EINs differ, and lists them as a conflict: check that neither EIN is a typo.
- It keeps a funder's programs apart, lists peer grants from every fragment (rejected notes included) and flags candidates that already fund the organization.
- It also adds funder-sweep survivors, found in "sweep" with a score and reasons, marked Unverified, and funders of similar groups nearby, found in "peers" with the peer grants as evidence. Treat both as leads: confirm each on the funder's own page or its IRS return before it can be a prospect.
- Then run `python3 -I <SKILL_DIR>/scripts/irs_check.py <WORK> --state <ST> --keywords "<cause keywords>"`. It reads the newest IRS return of every candidate that has an EIN, free, from the IRS's own e-file data, and writes `irs.md`: the "preselected only" box, a verdict, how to apply and the giving fit from the foundation's own grants list. Apply section 2a before bucketing. Funders marked "not in IRS e-file data yet" go to V2 for the older route. It also lists candidates with no EIN, which were not checked: find the EIN and run `irs_return.py` on it.
- Combine duplicates, keeping the most specific, best-sourced version of each field.
- Apply every `fact_corrections` entry to the fact sheet (Block A), and record the change.
- Resolve every listed conflict in section 4 before scoring.

## 2. Sort each funder into one bucket
| Bucket | Goes here when |
|---|---|
| **Prospects** | Open to this organization now or within the plan year, with a cash grant it can realistically win |
| **Partners to ask** | Already funds or donates to the organization, or the money flows through an existing relationship (food bank, network, county pass-through), or it's invitation-only but the organization has a contact there. Also a local group worth an introduction, such as a bank that can nominate the organization or someone who can write a support letter |
| **Small extras** | Under about $1,000, in-kind help, gift cards, or a third party (church, club, member) must apply |
| **Watch list** (the workbook's More Leads) | Fits but isn't open, needs an audit the organization lacks (unless the funder's own words name an alternative), needs a registration or sponsor it lacks, needs youth participation, or might accept requests but that's unknown. Also: no grant round in the last two years, or most of its recent grants go outside the organization's county and neighboring counties. Judge geography by where the grants go, not the funder's address: a foundation with a local office can still send most of its grants two counties away |
| **Rejected** | Wrong geography, wrong mission, excludes this kind of organization, preselected only, or national programs for large food banks only |

**Partners: say whether there is a tie.** The files' headings don't claim that a partner knows the organization, because some don't. So the "why" cell of every partner row must tell the reader, in its first words:
- a tie that `factsheet.md` or `facebook.md` shows, for example "Gave $5,000 in 2024" or "Hosts its monthly community dinner"; or
- "No tie found yet", then why it's worth asking, for example "No tie found yet. Its local branch nominated another charity in town for a $10,000 match in 2026".

Never write that a group knows, funds or supports the organization without that evidence. (In a December 2026 run, the old heading would have told a ministry that a bank and a hospital "already know" it, and nothing showed that.)

**Ask-first emails.**
- A funder that needs something the organization lacks (an audit, a registration, a sponsor) goes on the watch list, never among the prospects, even when a waiver seems likely. `validate_data.py` blocks a prospect whose text says the funder requires an audit when `org.has_audit` is false. When the fit is strong, make the watch entry actionable: its "when to look again" cell says to email now and what to ask (for example, whether a Form 990 and an unaudited financial statement will do), the Application Kit gets that email as a draft, and the calendar gets a Suggested line for it.
- A prospect whose eligibility the funder's pages leave open (whether the organization's town is inside a named region, whether a group with church ties counts as a "religious organization") keeps its place, and its first step is a short confirm-first email, drafted in the Application Kit. A rule that clearly excludes the organization isn't an open question: section 4 keeps that funder out.
- Draft at most three ask-first emails, for the strongest fits. For the others, the first step or the watch note says what to ask.

## 2a. IRS return verdicts (from `irs.md`; private foundations only)
| Verdict | Bucket |
|---|---|
| closed: box ticked, no application section | Rejected ("preselected only, per its <year> IRS return"), unless its own current website invites applications (a form, portal or deadlines): then the website wins, as in section 4 |
| unclear: box ticked, but an application section is filled in | Watch list with "contact first: its <year> return marks preselected only but also gives an application address". Never a top-5 pick |
| open: box not ticked, application section filled in | Eligible. Use the return's contact, form and deadline unless its website is newer and more specific |
| letter: box not ticked, no application details | Eligible by letter to the foundation; watch list unless its grants list or website shows it funds groups like this one |

A public charity (a 990 filer: community foundation, United Way) has no box; its own website governs. Use each return's grants list for the Fit score and the Top 5 fit test: grants in this state and grants that match the cause keywords are shown in `irs.md`. A return read by `irs_check.py` counts as read in this run, so it can make a prospect Confirmed.

## 3. Score each prospect 1-5 on five factors (25 max)
| Factor | 5 means | 1 means |
|---|---|---|
| Fit | Mission, geography and faith rules clearly match, and it has funded similar groups | Only loosely related |
| Size | Realistic award of $10,000+ for this organization | Under $1,000 |
| Effort | Short form or letter, no audit, no new accounts | Long proposal, audit, multi-year reporting |
| Timing | Actionable in the first three months after handoff | Nothing until late in the year, or dates unknown |
| Confidence | Every key rule confirmed on the funder's own current page | Only aggregator data |

Cut to the 8-15 highest scorers. Order the top 5 by score, breaking ties by which deadline comes first. Each top-5 entry needs a one-sentence "why it fits" and a concrete first step.

**Top 5 rule (two tests; `validate_data.py` enforces the first).**
1. Confirmed: its key rules are on its own current page, or on its IRS return read in this run. A funder known only from grant databases, Granted's copy of its return included, ranks below every confirmed prospect.
2. Fits: its recent grants include groups like this one (same cause or basic needs, a similar size, in the area). A foundation that accepts requests but gives mostly to its own parish and church schools isn't a top-5 pick, even when confirmed.

**Programs and peer grants.** Score each program of a funder on its own; `candidates.md` lists them separately. Use the "Peer grants seen" section for amounts and "similar groups funded", even when the grant was spotted in a rejected note. A funder found in "peers" has given to similar groups nearby in the last five years: that supports Fit, but it still needs an open door (section 2a or its website).

## 4. Resolve conflicts
Make a table of conflicts: topic, what each source says, and your resolution. Default rules:
- A funder's own current page beats any aggregator or news story.
- A rule that would exclude the organization wins until a verifier disproves it. Keep the funder out or on the watch list in the meantime. One exception: when a tax return's "preselected only" box conflicts with the funder's own current website inviting applications (a form, portal or deadlines), the website wins. Keep it as a prospect and note the conflict, with a quick email to confirm as the first step.
- If two official pages disagree (for example a parent company page and a regional page), use the one that governs the organization's region, and note the other.
- "Already funds the organization" (flagged by the merge script): move it to Partners to ask, as a renewal or a larger request. Never list it as a new prospect.

## 5. Timing scan (do not skip)
List every action needed in the first 45 days after the planned handoff date. For each one, check:
- Is this the only window this year? (For example, a quarterly funder whose hunger round happens once a year.)
- Does it need an invitation, account setup or verification first?
- Is the organization closed for holidays during the window?

If any once-a-year window closes within about 30 days, it becomes the **urgent** item. It gets a red box at the top of every deliverable, a ready-to-send draft in the Application Kit, and a recommended handoff date early enough to meet it. Bring the handoff date to the user at Checkpoint B, or earlier if it changes the schedule.

## 6. Shortlist file contents
- Method and scoring table, with factor scores, for each prospect
- Top 5 table and full prospect table
- Partners, small extras, watch list and rejected list, each with reasons
- Conflicts table and fact-sheet corrections
- Timing scan, with the recommended handoff date
- Common application packet: the documents that most prospects require
