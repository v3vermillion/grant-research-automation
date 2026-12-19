# Lessons from real runs (check every one)

These are mistakes made or nearly made on earlier runs. Each is a check to run before delivery. The examples are kept generic on purpose.

## Finding the organization
- **Don't conclude "no website/email" from directory listings.** Search at least four ways: "<org> official website" in Tavily, the city's local-organizations page, the org's Facebook intro (search snippets show email and site), and donation-platform and database profiles (Benevity, Zeffy, Cause IQ, Candid). This was missed once and the user had to correct it. Tavily found the site on its first query.
- **Annual numbers only.** Monthly social-media counts don't add up to the annual figure. Use the website's annual total or the 990 Part III program description.
- **Old pages.** A donation page can be 10+ years old ("funded solely by private donations"). Check it against recent Facebook posts and the latest 990.

## Funder rules that flipped a verdict
- **Church pass-through bans.** Denominational grants may require the congregation to run the ministry itself and forbid passing money to a separate nonprofit, even one housed in the church.
- **Tiny store gifts.** Some "donation request" programs give $25-$50 gift cards. These go in small extras, not prospects.
- **Preselected-only family foundations.** Grant databases disagree about this, so read the box and the Part XV text on the foundation's own latest 990-PF, using the IRS route under "Tool routes". One family foundation that databases left unclear turned out, on its own return, to have the box unchecked, letters to its president, and no form, deadline or restriction. When the box is checked but the foundation's own current website takes applications (portal and deadlines), believe the website, which is newer and more specific, and note the conflict.
- **Organizational email required.** Some retailer grant portals require an organizational email address for every user. Gmail and Yahoo may stall verification, so add "set up an organizational email" to the kit.
- **Religious-organization and operating-cost exclusions.** Utility and corporate programs may exclude "religious organizations" and day-to-day operating costs. Frame the request as a defined project, use the IRS mission wording, and state that help carries no religious requirement (once confirmed). Flag these, don't reject: a test run lost a good utility program by rejecting it.
- **One entry per program.** A bank can run an open sponsorship program and an invitation-only grant program side by side. Filed as one record, the invitation-only rule sank the open program in a test run.
- **Giving fit beats an open door.** A foundation can accept requests and still be a poor pick: one gave mostly to its own parish and church schools; another had an office in the service area but sent most grants to a city two counties away. Look at where the last 10 grants went.
- **Search civic clubs one at a time.** "<City> Kiwanis grant" found a club's own grant page first. A bundled search for several clubs at once found nothing.
- **Sweep neighboring counties.** Foundations one county over often fund across the line. A city list limited to the organization's own county missed one.
- **Peer grants hide in rejected notes.** A test run saw a $15,000 grant from a strong prospect to a peer organization, but logged it under the rejected peer, so the figure never reached the prospect's row. Record every peer grant in "peer_grants".
- **Audit requirements.** Some family foundations require an audit. Community-foundation portals often accept "the most recent financial statement if no audit is available". Quote the exact rule.
- **Geography fine print.** A press release may name a wider area than the Apply page ("the city and two counties" vs. "two counties"). Membership-based funds may need the organization's city to be a member. Service clubs may say "City of X" even when their grants reach the whole school district.
- **Invitation-only rounds with one topic a year.** A quarterly funder that funds one cause in only one quarter makes the handoff date urgent. Always run the timing scan.
- **Aggregator quirks.** Databases may list a small charity as a "foundation" because it gives gift cards to clients (990 grants to individuals). Aggregator grant sizes often conflict with each other, so use ranges and label the source.
- **Dates.** Pages labeled "2026 Application" can link to the 2025 process. Recurring dates are often printed without a year. Corporate parent and regional pages can give different reopening dates.

## Tool routes (tested December 18, 2026)
**What works**
- **Official IRS return text (Firecrawl, tested).** Use the Firecrawl `irs-gov` `tax-statistics/teos_get` with `{ein, databases:["copies_of_returns"]}` (5 credits), which lists every return with its apps.irs.gov PDF link. Then `firecrawl_scrape` that PDF with `parsers:["pdf"]` (about 1 credit per page; cap it with `pdfOptions.maxPages`). The text includes Part XV lines 2a-2d, the "preselected only" checkbox and the full grants-paid list. Tavily cannot fetch apps.irs.gov PDFs. `form990_get` by object id returned not_found for recent filings, so use TEOS.
- **Official IRS return text (TinyFish backup, tested with Firecrawl out).** `run_web_automation` on `projects.propublica.org/nonprofits/organizations/<EIN>` opened a family foundation's latest 990-PF full filing (a return filed five months earlier) and reported the "preselected only" box and the application section: mailing address, "requests in writing", deadlines and restrictions. That's newer than Granted's copy. ProPublica blocked the raw XML, and the run once misspelled the foundation's name, so match the EIN and check the name and address. Browser runs use TinyFish credits (the free tier includes a small allowance), so keep them to returns that settle a question.
- **Facebook posts (tested).** Use Tavily search with `include_domains: ["facebook.com"]`, which returns post snippets; run several queries. The Firecrawl `scrapecreators` `facebook/profile-posts` reader works (3 posts per call, 1 credit each) but is retired here, because Firecrawl is saved for IRS returns. Direct page fetches fail.
- **Granted connector (tested).** `get_funder` returns a free 990-PF profile: deadlines, restrictions, phone, officers, 5-year giving and recent grants. It matched a family foundation's return exactly, but its data stopped at 2022-2023. `search_grants` is noisy: about 3 of 10 results were real leads for a local pantry, and "AI-discovered" items need checking.
- **Candid connector (free account).** `search_organizations` gives organization lookups and the flags accepts_applications and has_open_funding_opportunities. Who funded whom, grant histories and recommendations need a paid subscription. Don't imitate them with web search and call it Candid data.
- **Cause IQ profile pages (Tavily extract, advanced).** These give the financial table, "Who funds", personnel, the 990 list and "Organizations like".
- **Funder sweep via Instrumentl city pages (tested).** `instrumentl.com/foundations/<state>/<city>/human-services` lists the top ~30 foundations per city by giving, readable with Tavily extract (advanced, about 2 credits per 5 pages). Wealthy-suburb pages surface mid-size family foundations that big-city pages miss; big-city pages mostly show large funders.
- **Granted search_funders matches names only.** Topic phrases like "hunger food basic needs <city>" return nothing, and "hunger" in one state returned 4 foundations. Use it to resolve a known name, not to discover. Candid with a quoted name also resolves the EIN and gives an accepts_applications flag.
- **Granted get_funder shows only the top 10 recent grants by size.** Small grants to small groups from big foundations won't appear, so a missing grant there is not evidence of no fit.
- **Costs (measured).** Each subagent costs about 90,000 tokens just to start. Tavily search is 1 credit (2 advanced). Extract is 1 credit per 5 URLs (2 advanced). tavily_research costs 4-110 credits (mini) or 15-250 (pro). The Tavily free plan is 1,000 credits a month.
- **Subagents have the tools (tested).** A probe agent loaded Tavily, Granted, Candid and Firecrawl, and wrote files the main agent could read. Tool results saved with `_save_result_to_file` live under /tmp for the session and can be read by path.

**What doesn't work**
- **Enumerating foundations through the IRS master list** (Firecrawl `firecrawl-irs-nonprofits` `organizations/list`): statewide only, 1 credit per record. Thousands of credits for one county, so don't.
- **Cause IQ "Who funds" beyond the top 3** needs a paid subscription.
- **Script-rendered pages through Tavily or WebFetch:** ProPublica full-filing pages and XML downloads (bot check), Cause IQ's 990 PDF viewer and philanthropy.org reports return only a page shell. A TinyFish browser run can read ProPublica's full-filing pages.
- **Tavily extract can serve stale pages.** Tavily returned a foundation's apply page showing last year's cycle, while the live page (WebFetch) showed the new one with different dates. A check built on that copy wrongly called a correct date an error. Read every date live with WebFetch, or with TinyFish if WebFetch fails.
- **Firecrawl credits:** the free daily allowance is small and shared by every chat on the account, and it ran out in two runs in a row. It refreshes daily (the refusal message gives the time). Spend it only on IRS returns that settle a question; use Tavily for everything else. Its absence cost a test run no recall: every miss came from search, judgment or merging.
- **A TinyFish chat needs a fresh start.** After connecting TinyFish or changing its permissions, open a new chat: an existing chat keeps the tool list it started with, and refreshing doesn't help.
- **WebFetch:** it only works on URLs that appeared in search results or in the user's messages.
- **Login-only application forms** (many foundation and community-foundation portals) can't be read by anyone without the organization's own account. Label them "documents visible after login".

## Deliverables
- **Anonymity:** PDFs carry an Author field, so set it to the sender ("A local volunteer"). Run `check_outputs.py --sender "<sign-off>" --forbid "<real name>"` before handing over.
- **Print version:** a spreadsheet prints badly (links show as "Open link", sheets come out on legal paper, and the wording refers to "tabs"). Use `build_print_packet.py` for hand delivery.
- **Handoff timing:** check the organization's hours and holiday closures. A busy distribution day is a bad day for a drop-off.
- **Email:** keep it short. Say no reply is needed, point to the urgent item, and include no sender name unless the user wants one.
