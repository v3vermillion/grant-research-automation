# Grant Research Automation

A Claude plugin that turns one line into a researched, fact-checked grant prospect list for a U.S. nonprofit. It was built for volunteers who want to give a small nonprofit a no-strings gift: a list of funders that actually fit, with deadlines, amounts, how to apply, and ready-to-use text.

```
Use grant-research-automation for Example Community Pantry, Springfield IL. Go.
```

That line runs the whole process, start to finish, with no questions.

Don't have an organization in mind? Leave the name out:

```
Use grant-research-automation. Go.
```

**Find mode** screens every U.S. charity in the IRS files for need (county poverty, cash on hand, falling revenue, few foundation funders), checks the best candidates on the web, and posts the one that most needs a grant list right now, with the line that starts its run. Add `find and run` to go straight into the research.

## What you get

- **A spreadsheet** with tabs for Start Here, the Top 5, all prospects, More Leads, a 12-month calendar, and an Application Kit of ready-to-paste text
- **A one-page PDF summary** of the top 5 and the next two months
- **An optional print packet** for organizations without an email address
- **A draft handoff email** for you to review and send yourself

See [`examples/`](examples/) for sample output. The example organization, funders, people and links are all made up.

## How it works

1. **Identity and info check.** Finds the organization's EIN, website, email and tax filings, and reads its newest tax return free from the IRS's own e-file data. The run stops early if the group files only the small 990-N postcard, or if there isn't enough public information to do good work.
2. **Research.** Parallel research agents cover foundations, companies, faith and civic groups, government programs and peer grantees, plus a sweep of local foundations. A script also lists who already funds similar groups nearby, from foundations' own tax returns.
3. **Grading, merging and tax-return check.** Scripts grade each research report, rerun thin ones once, and merge everything into one candidate list. Then every candidate foundation's newest IRS return is read (free): most family foundations only fund groups they pick themselves, and the return says so.
4. **Independent verification.** Three separate agents re-check every claim against the funder's own website or IRS return. Funders that can't be confirmed are kept out of the top 5.
5. **Final review and build.** A validator blocks unquoted deadlines, missing links and leftover placeholders. Then the files are built and checked.

## Ground rules built into the plugin

- **Research only.** It never contacts the organization, a funder, or anyone else.
- **You send the email.** It only drafts it.
- **Anonymous by default.** Files are signed "A local volunteer" unless you choose another sign-off, and your name is kept out of the file metadata.
- **Every fact has a source.** Firm deadlines must be backed by the funder's own words, read live.

## Requirements

- A Claude plan that can use skills, plugins and code execution
- Free accounts with these services, which the plugin connects to:

| Service | Used for | Free tier |
|---|---|---|
| [Tavily](https://www.tavily.com/) | Main web search and page reading | 1,000 credits a month |
| [Firecrawl](https://www.firecrawl.dev/) | Backup for IRS returns the IRS hasn't posted yet | Small daily allowance |
| [TinyFish](https://www.tinyfish.ai/) | Backup for search, page reading and tax returns | Search and fetch are free; browser runs use starter credits |
| [Candid](https://candid.org/) | Nonprofit lookups and grant history counts | Free account |
| [Granted](https://grantedai.com/) | Foundation profiles and grant search | No account needed |
| [Apify](https://apify.com/) (optional) | Facebook page details and recent posts, and live page reads | $5 of usage a month; a run uses about $0.30-0.50 |

Apify isn't bundled: connect it yourself from Claude's connector directory if you want it. Without it, the plugin uses Tavily for those jobs.

Also used, free and with no account: the IRS's public e-file data and business master file, Census county poverty estimates, and the public grants index at funders.opengrants.io.

A Standard run uses up to about 340 Tavily credits. A Deep run uses up to about 900, nearly a free month. When a service runs out, the plugin switches to a backup and tells you.

## Install

**In Claude (web or desktop):** go to the Plugins page, choose **Add**, then **Add marketplace**, and enter `https://github.com/v3vermillion/grant-research-automation`. Or download [`dist/grant-research-automation.plugin`](dist/grant-research-automation.plugin) and choose **Upload plugin**. Then sign in to each of the five services when Claude asks.

**In Claude Code** (version 2.1.275 or later):

```
/plugin install grant-research-automation --marketplace v3vermillion/grant-research-automation
```

On older versions, add the marketplace first:

```
/plugin marketplace add v3vermillion/grant-research-automation
/plugin install grant-research-automation@grant-research-automation
```

Then run `/mcp` and sign in to each service.

## Options

Add any of these words to the start line:

| Word | Effect | Default |
|---|---|---|
| `deep` | More research agents and a bigger funder sweep (80–120 minutes) | Standard (50–80 minutes) |
| `print` | Also build the print packet | Only if no email is found |
| `sign as <name>` | Your sign-off | "A local volunteer" |
| `send by <date>` | Target send date | As soon as it's ready |
| `ask me first` | Ask five setup questions before starting | No questions |
| `go anyway` | Run even if Tavily is out of credits, on free web search | Stop and say so |
| *(no organization name)* | Find mode: pick the organization that most needs a grant list | — |
| `find and run` | Find mode, then a full run for the pick | Find only |
| `christian` | Find mode considers only Christian or Christian-value missions | Any mission |

Find mode skips organizations listed in `references/done_orgs.csv` (empty in a fresh install; add one line for each organization you serve) and any named as already served in the request, in memory or in the current Project.

## Limits

- It's for U.S. nonprofits that file a full Form 990 or 990-EZ.
- Funders change their rules and dates. The files' "Verified" column says where each item was checked, and you should review everything before sending.
- IRS data runs 6 to 18 months behind, so Find mode also checks each candidate's website, Facebook page and state record before picking it.
- Runs use a lot of tokens: each research agent costs roughly 90,000 tokens just to start.

## License

MIT. See [LICENSE](LICENSE).
