# Find mode: pick the next organization most in need

Started when the request names no organization and says "go", "find", "next" or "who's next". It finds the U.S.
charity that most needs a free grant prospect list right now, checks it, and posts the pick with the line that starts
its run. "find and run" in the request continues straight into Step 1 for the pick. Find mode spends no Firecrawl or
TinyFish credits, and Tavily credits only if WebSearch is refused (section 3); Apify spend is about 2-10 cents
(Facebook checks only).

What "most in need" means here: a charity that serves people directly (food, shelter, recovery, home repair,
pregnancy help, clinics, emergency aid), in a high-poverty county, short of cash, losing revenue or running deficits,
with few foundation funders, and still open with a public email. "christian" in the request limits it to Christian or
Christian-value missions (the script's default); otherwise pass `--any-faith`.

## 1. Skip list (who's already served)
Write `<WORK>/skip.txt`, one name per line (add ", ST" when known), from every source this session can see:
- names in the request ("skip ...", "done: ...")
- memory files and Project docs that mention grant lists sent, picked or in progress (read any memory file whose
  description mentions this skill or grant lists; grep Project docs for "sent")
- this Project's past chats: conversation_search "grant list sent" and "grant-research-automation", if available
`references/done_orgs.csv` is the standing list, passed separately. It is empty in a fresh install: people who keep their own copy of the plugin add a line for each organization they serve; everyone else names them with "skip" in the request. The script skips every organization on it, whatever its status: "picked" means chosen or its list was built but not yet emailed, "sent" means it was emailed.

## 2. Data screen (free, about 45 seconds; cached for 30 days after)
```
python3 -I <SKILL_DIR>/scripts/find_next.py <WORK> --done <SKILL_DIR>/references/done_orgs.csv --skip-file <WORK>/skip.txt --top 10 --any-faith
python3 -I <SKILL_DIR>/scripts/shortlist.py <WORK> --n 50
```
Leave out `--any-faith` when the request says "christian".
- `find_next.py` screens every 501(c)(3) on the IRS business master file and the two newest years of IRS return
  extracts, adds county poverty from the Census SAIPE file, and scores need (`ranked.json`, `top.md`). It exits 2 if a
  data source can't be reached: stop and say which; never pick from memory.
- `shortlist.py` corrects food pantries and other goods-heavy charities to a cash basis from their own IRS return
  (donated food counts as revenue and expense and made one $142K-cash pantry look like $5.4M), then adds the funder
  test from the free grants index (well funded: dropped; few or no funders: points). It writes the web-check order to
  `shortlist.md`.

## 3. Web checks, in order, four at a time
Take candidates from `shortlist.md` in order, four at a time. The pick is the FIRST candidate that passes every check in
the table below. Run two free searches for EVERY candidate, all eight for the batch in one message:

1. **Ordinary search:** WebSearch with query `<name> <city> <state>`.
2. **Facebook-only search:** WebSearch with the same query and `allowed_domains: ["facebook.com"]`.

Never skip the second search, even when the first finds a website. Ordinary results often leave Facebook pages out, and
for a small ministry Facebook can be the only place with a current email or a recent post. (On Dec 26, 2026 the top-ranked candidate in a live run
had nothing of its own in an ordinary search. The Facebook-only search listed its page first, with a public email, and its
newest post was one day old. Without that search it would have been passed over.)

**Is the page really theirs?** Count a website or Facebook page only when both are true:
- The name matches, or is a former or short name of the same charity, AND the city and state match `shortlist.md`. If the
  page shows no city, a second detail must match instead: the street address, the phone, or the director's name on its IRS
  return (`python3 -I <SKILL_DIR>/scripts/irs_return.py <EIN>`). Same-name pages are common: one Facebook-only search for
  a small ministry returned ten groups with nearly the same name, none of them in its town.
- The page says something: an intro, an email, programs or posts. A bare listing with only a name, a category and a few
  likes is made by Facebook, not by the charity, and doesn't count.

If neither search finds a page of its own and you have seen a former or short name (on its IRS return, ProPublica or
Cause IQ), run the Facebook-only search once more with that name. If WebSearch is refused because of a session limit, use Tavily search
instead (search_depth "basic", 1 credit each; for the Facebook-only search add `include_domains: ["facebook.com"]`).

**Keep a record.** After each batch, add one line per candidate to `<WORK>/webchecks.md`:
`<rank>. <name>, <ST> | ordinary: <website or Facebook URL, or none> | Facebook-only: <page URL, or none> | <PICK, or FAIL at <check>: <reason>>`
A candidate can't fail "Web presence", "Public email" or "Still open" until its Facebook-only search is done and recorded.

| Check | How (cheapest first) | Fails when |
|---|---|---|
| Web presence | the two searches above; then, for a website, `python3 -I <SKILL_DIR>/scripts/check_site.py <url>` (add `--christian` only when the request says "christian"; free: emails, faith words, service words, closure words, newest year) | both searches are done and neither found a website or Facebook page that is really theirs |
| Public email | `check_site.py` emails; if none, Apify `facebook-pages-scraper` on its Facebook page (about 1 cent; tested: found an email that was on no website) | no email on its site or Facebook intro |
| Email is current | the address is on its own domain, named for the charity, or shown on its own site or Facebook intro. If its site and its Facebook intro show different emails, use the one from whichever was updated more recently | only a person's address seen on an old page |
| Christian mission (only with "christian") | its own words: site faith words (`check_site.py` faith_hits 3+), mission statement or Facebook intro | no faith language anywhere it writes about itself |
| Serves people directly | programs on its site or Facebook | preaching, media, overseas missions, regranting, schools |
| Still open | a dated sign within 6 months: Apify `facebook-posts-scraper` with resultsLimit 3 (about 2 cents), news, or its state registry (tested: a live Kentucky record showed an August 2026 report when a search snippet showed 2024) | closure or "final" notice; nothing dated in 12 months |
| Not closing | `check_site.py` closing words; WebSearch "<name> closing" | announced closure or merger |

Re-read a live page before calling a date stale: search snippets and cached copies can be months old.
If no candidate in `shortlist.md` passes, rerun `shortlist.py <WORK> --n 100` and continue in order.

## 4. Post the pick
With SendUserMessage: name, city and state, EIN, the need reasons from `ranked.json` "why", each check's evidence
(email and where it was found, faith quote of 25 words or fewer, latest dated activity), funders on record, and:
- the start line: `Use grant-research-automation for <Name>, <City ST>. Go.`
- the line for `references/done_orgs.csv`: `<ein>,<name>,<city>,<ST>,picked,<date>`
- one sentence on the limits: it is the highest-scoring charity that passes every check on public data; IRS
  figures run 6-18 months behind (the newest master-file figures and the live checks narrow that), and private
  facts (a pending grant, a planned closure not yet announced) can't be seen.
For "find and run", go on to Step 1 with the identity already known.

## Tested December 2026
- Backtest: with a past hand-picked gift taken off the done list, it ranked that organization first in `shortlist.md`
  (34.5%-poverty county; under 1 month of cash; revenue down 30%).
- A pantry picked by hand for having 2-6 months of cash is not a Find-mode pick: on a cash basis it had 4.8 months of
  cash in a 13.8%-poverty county. Find mode looks for the deepest need, not that window.
- First live run, with ordinary searches only: it passed over the first six candidates and picked the seventh.
- Second live run, with the Facebook-only search added: the first-ranked candidate passed every check and was the pick.
  Its page had not shown up in the ordinary search.
- Facebook-only search on three other small ministries: one had only a bare listing, and the other two had only pages of
  other groups with similar names. That is why the "really theirs" test exists.
- Done-list check: none of 14 served organizations appeared in the ranking.
