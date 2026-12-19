# Grant Research Automation

A Claude plugin that turns one line into a researched, fact-checked grant prospect list for a U.S. nonprofit. It was built for volunteers who want to give a small nonprofit a no-strings gift: a list of funders that actually fit, with deadlines, amounts, how to apply, and ready-to-use text.

```
Use grant-research-automation for Example Community Pantry, Springfield IL. Go.
```

That line runs the whole process, start to finish, with no questions.

## What you get

- **A spreadsheet** with tabs for Start Here, the Top 5, all prospects, More Leads, a 12-month calendar, and an Application Kit of ready-to-paste text
- **A one-page PDF summary** of the top 5 and the next two months
- **An optional print packet** for organizations without an email address
- **A draft handoff email** for you to review and send yourself

See [`examples/`](examples/) for sample output. The example organization, funders, people and links are all made up.

## How it works

1. **Identity and info check.** Finds the organization's EIN, website, email and tax filings. The run stops early if the group files only the small 990-N postcard, or if there isn't enough public information to do good work.
2. **Research.** Parallel research agents cover foundations, companies, faith and civic groups, government programs and peer grantees, plus a sweep of local foundations.
3. **Grading and merging.** Scripts grade each research report, rerun thin ones once, and merge everything into one candidate list.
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
| [Firecrawl](https://www.firecrawl.dev/) | Reading IRS tax returns | Small daily allowance |
| [TinyFish](https://www.tinyfish.ai/) | Backup for search, page reading and tax returns | Search and fetch are free; browser runs use starter credits |
| [Candid](https://candid.org/) | Nonprofit lookups and grant history counts | Free account |
| [Granted](https://grantedai.com/) | Foundation profiles and grant search | No account needed |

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

## Limits

- It's for U.S. nonprofits that file a full Form 990 or 990-EZ.
- Funders change their rules and dates. The files say how sure each item is, and you should review everything before sending.
- Runs use a lot of tokens: each research agent costs roughly 90,000 tokens just to start.

## License

MIT. See [LICENSE](LICENSE).
