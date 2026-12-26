# data.json: the single source for all deliverables

`scripts/build_workbook.py`, `scripts/build_onepager.py` and `scripts/build_print_packet.py` all read this one file. To change any fact, edit data.json and rebuild. `assets/example-data.json` is a complete example for a fictional pantry; every organization, funder, person, address and link in it is made up.

Write in plain language for volunteers, not grant professionals. Keep every fact traceable to the shortlist and verification files.

| Field | Type | Notes |
|---|---|---|
| `org.name` | text | Legal or public name, e.g. "Example Community Pantry" |
| `org.short` | text | Short name used in labels, e.g. "ECP" |
| `org.ein`, `org.city`, `org.address`, `org.email`, `org.phone` | text | From the fact sheet |
| `org.has_audit` | true / false | true only if the fact sheet confirms audited financials (990 Part XII line 2c, or the organization's own site); otherwise false. `validate_data.py` uses it to keep audit-required funders off the prospect list |
| `plan_year` | number | The year the calendar covers |
| `prepared` | text | e.g. "December 2026" |
| `sender` | text | Sign-off, file author, and the "A free gift from ..." subtitle on the workbook, one-pager and print packet ("A volunteer" becomes "a volunteer"; a name stays as written). Default "A local volunteer" (anonymous). |
| `title` | text | Optional. Default "<year> Grant Opportunities for <name>" |
| `file_stem`, `onepager_stem`, `packet_stem` | text | Optional file names. Use only letters, digits, spaces, `.`, `_` and `-`. The builders remove anything else, such as the `/` in a name |
| `what_this_is` | text | 2-3 sentences: how many funders were researched, the fit criteria, the second-check note, and "Nobody has contacted any funder on <short>'s behalf." |
| `urgent` | object or null | `heading`, `text` (plain), `pdf_text` (may use `**bold**`). Only when the timing scan finds a once-a-year window closing soon |
| `print_note` | text | Optional cover line for the print packet, e.g. that the same files were emailed on a date |
| `prospects` | list | Ranked best first. Fields below |
| `partners` | list of [who, what to ask, why, contact] | Groups to call or write, with no application. Start each "why" with the known tie ("Gave $5,000 in 2024") or with "No tie found yet". See "Partners" in `compile-and-score.md` |
| `extras` | list of [program, what, when, how] | |
| `watch` | list of [funder, why not now, when to look again] | For an ask-first case, "when to look again" says to email now and what to ask, and the draft goes in `kit_texts` |
| `calendar` | list of {when, who, what, type, near_term} | In date order. `type` is Published, Expected, Suggested or Rolling. Set `near_term: true` on the 8-11 items for the next two months; these go on the one-pager |
| `checklist` | list of [item, who asks, where to get it] | Application Kit documents |
| `kit_texts` | list of {heading, note, text, page_break_after} | Ready-to-use text: organization description, urgent-item email, ask-first emails, required statements, phone script. For an ask that goes through a third party (an Elks lodge, a church, a club member), follow `references/lessons.md`. Use `[Name]`-style placeholders only here |
| `onepager.ready` | list | Optional; up to 8 short checklist lines |
| `onepager.partner_lines` | list | Optional; up to 4 lines, `**Who:** what to ask`. They print under "Worth a call or email (no application)", so say it in the line if the group already helps |
| `onepager.calendar_rows` | number | Optional; the starting cap (default 11). The script trims rows until the page fits |
| `email` | {to, subject, body} | The handoff email. It is not used by the builders; it is the draft shown to the user |

## Prospect fields
| Field | Example |
|---|---|
| `name` | "The Smith Family Foundation" |
| `type` | Foundation / Corporate / Faith / Civic / Government |
| `amount` | "$1,100–$20,000; food programs usually get $10,000" |
| `amount_short` | Optional shorter version for the one-pager |
| `next` | "Mon, Mar 1, 2027 (second round Aug 1)" or "2027 dates not published (2026: Apr 1 – Aug 1)" |
| `how` | Steps to apply, including the account or portal needed |
| `effort` | Low / Medium / High |
| `watch` | Every disqualifier or framing note, in plain words |
| `similar` | Peer grantees with amounts and years |
| `contact` | Name, title, email, phone and address, if published |
| `sure` | "Confirmed on funder's site" / "Confirmed on its IRS return (<year>)" (read in this run) / "Partly confirmed. <what isn't>" / "From its IRS filing (<year>), via Granted. Confirm by phone" (database copy only). The top 5 may use only the first three; `validate_data.py` enforces it |
| `next_quote` | Required when `next` states a firm date: the funder's own words containing every firm date in `next` (opening, closing, second round), with the URL, read live (WebFetch), e.g. "\"Applications Closed: January 11, 2027\" (https://...)". Not needed for "Expected", "Not published; last was ..." or rolling dates. `validate_data.py` enforces it |
| `link` | A full official URL. Never an aggregator URL unless the funder has no site (then a ProPublica page) |
| `why`, `first` | Required for the top 5: one sentence on why it fits, and the concrete first step |

Dates: include the weekday for exact dates ("Fri, Jan 15, 2027") and check every weekday with Python before building.
