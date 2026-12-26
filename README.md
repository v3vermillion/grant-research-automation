# Grant Research Automation

A free, open-source Claude plugin that builds a researched, fact-checked grant prospect list for a U.S. nonprofit from public sources. It was made for volunteers who want to give a small nonprofit a no-strings gift: a short list of funders that actually fit, with deadlines, amounts, how to apply and ready-to-use text.

```
Use grant-research-automation for Example Community Pantry, Springfield IL. Go.
```

That one line runs the whole process, start to finish, without questions. Not sure who to help? Leave the name out and the plugin finds the U.S. charity that most needs a grant list right now:

```
Use grant-research-automation. Go.
```

## Contents

- [What you get](#what-you-get)
- [Quick start](#quick-start)
- [Requirements](#requirements)
- [Install](#install)
- [Connect the services](#connect-the-services)
- [Use it](#use-it)
- [How it works](#how-it-works)
- [Costs and limits](#costs-and-limits)
- [Troubleshooting](#troubleshooting)
- [Repository layout](#repository-layout)
- [License](#license)

## What you get

- **A spreadsheet** with a Start Here tab, the top 5 funders, every prospect, more leads to watch, a 12-month calendar and an Application Kit of ready-to-paste text
- **A one-page PDF summary** of the top 5 and the next two months of deadlines
- **An optional print packet** for organizations without an email address
- **A draft handoff email** for you to review and send yourself

See [`examples/`](examples/) for sample output. The example organization, funders, people and links are made up.

## Quick start

Setup takes about 15 minutes, once.

1. **Turn on code execution in Claude.** In Claude on the web or the desktop app, open Settings › Capabilities and turn on **Code execution and file creation**.
2. **Create free accounts** with [Tavily](https://www.tavily.com/), [Firecrawl](https://www.firecrawl.dev/), [TinyFish](https://www.tinyfish.ai/) and [Candid](https://candid.org/). Granted needs no account. Apify is optional (see [Requirements](#requirements)).
3. **Install the plugin.** Open [claude.ai/plugins](https://claude.ai/plugins), choose **Add** › **Add marketplace**, and enter `https://github.com/v3vermillion/grant-research-automation`.
4. **Connect the services.** Open the plugin on the Plugins page and connect each service, signing in with the accounts from step 2. Claude also asks the first time a service is needed.
5. **Start a run.** Open a new chat and type:
   `Use grant-research-automation for <organization name>, <city and state>. Go.`
6. **Review and send.** When the files arrive (usually in 50 to 80 minutes), read them, then send the email yourself. The plugin never sends anything.

## Requirements

**Claude.** Plugins and skills are available on every Claude plan, on the web and in the desktop app, with code execution turned on (Quick start, step 1). A run is long, about 12 to 19 research agents over an hour, so a paid plan with higher usage limits is recommended. On Team and Enterprise plans, an owner may need to allow plugins and these connectors first.

**Services.** The plugin connects to these with your own accounts:

| Service | What it's used for | Account | Free tier |
|---|---|---|---|
| [Tavily](https://www.tavily.com/) | Main web search and page reading | Required | 1,000 credits a month |
| [Firecrawl](https://www.firecrawl.dev/) | Backup for tax returns the IRS hasn't posted yet | Recommended | Small daily allowance |
| [TinyFish](https://www.tinyfish.ai/) | Backup for search, page reading and tax returns | Recommended | Search and page reading are free; browser runs use starter credits |
| [Candid](https://candid.org/) | Nonprofit lookups and grant-history counts | Recommended | Free account |
| [Granted](https://grantedai.com/) | Foundation profiles and grant search | None needed | Free |
| [Apify](https://apify.com/) | Facebook page details and recent posts, and live page reads | Optional | $5 of usage a month; a run uses about $0.30 to $0.50 |

**Free public data**, used without any account: the IRS's e-filed tax returns and exempt-organization files, Census county poverty estimates, and the public grants index at [funders.opengrants.io](https://funders.opengrants.io).

## Install

### Claude on the web or desktop

Open [claude.ai/plugins](https://claude.ai/plugins) and choose **Add**, then either:

- **Add marketplace** and enter `https://github.com/v3vermillion/grant-research-automation` (updates arrive automatically), or
- **Upload plugin** and choose [`dist/grant-research-automation.plugin`](dist/grant-research-automation.plugin), downloaded from this repository.

Make sure the plugin is turned on under **Your plugins**.

### Claude Code

In Claude Code 2.1.275 or later:

```
/plugin install grant-research-automation --marketplace v3vermillion/grant-research-automation
```

On older versions, add the marketplace first:

```
/plugin marketplace add v3vermillion/grant-research-automation
/plugin install grant-research-automation@grant-research-automation
```

Then run `/mcp` and sign in to each service.

## Connect the services

The plugin brings connectors for Tavily, Firecrawl, TinyFish, Candid and Granted. To connect one, open the plugin on the Plugins page, select the service, choose **Connect** and sign in. Claude also prompts you the first time a run needs a service you haven't connected.

**Make sure each connector uses your own account.** Some sign-in flows can create a new account under a private-relay email address that you can't sign in to on the service's website. If that happens with Tavily, connect it with your own API key instead:

1. Sign in at [tavily.com](https://www.tavily.com/) and copy your API key from the dashboard.
2. On the Plugins page, choose **Add** › **Add custom connector** and enter `https://mcp.tavily.com/mcp/?tavilyApiKey=<your key>`. (The Free Claude plan allows one custom connector.)

The plugin finds Tavily under any connector name. Never paste an API key into a chat.

**Apify (optional).** Connect Apify from the Plugins page if you want it. It reads an organization's Facebook page and recent posts (the page often lists an email the website doesn't, and thank-you posts name current supporters) and reads web pages live. Without it, the plugin uses Tavily for those jobs. Each run checks your Apify balance and spends at most $0.50.

## Use it

### Build a list for an organization

Open a new chat and name the organization, with its city and state:

```
Use grant-research-automation for Westside Food Pantry, Dayton OH. Go.
```

The run posts a short status after the first check, then keeps going on its own. You can leave and come back; the files arrive in the same chat.

### Find who to help next

Leave the organization out:

```
Use grant-research-automation. Go.
```

**Find mode** screens every U.S. charity in the IRS files for need (county poverty, cash on hand, falling revenue, deficits and how few foundations fund it), corrects food pantries for donated food, checks the strongest candidates on the web (website, public email, direct service, recent activity, no closure notice) and posts the first one that passes every check, with the line that starts its run. It costs no search credits. Add `find and run` to go straight into the research.

To skip organizations you've already helped, name them in the request:

```
Use grant-research-automation. Go. Skip Westside Food Pantry, OH; Hope House, KY.
```

Find mode also skips organizations named as already served in Claude's memory or in the current Project. If you keep your own copy of the plugin, you can list them in `references/done_orgs.csv` instead.

### Options

Add any of these words to the start line:

| Word | Effect | Default |
|---|---|---|
| `deep` | More research agents and a bigger local-foundation sweep (80 to 120 minutes) | Standard (50 to 80 minutes) |
| `print` | Also build the print packet | Only if no email is found |
| `sign as <name>` | Your sign-off on the files and email | "A local volunteer" |
| `send by <date>` | Target send date | As soon as it's ready |
| `ask me first` | Ask five setup questions before starting | No questions |
| `go anyway` | Run even if Tavily is out of credits, on free web search | Stop and say so |
| *(no organization name)* | Find mode: pick the organization that most needs a list | — |
| `find and run` | Find mode, then a full run for the pick | Find only |
| `christian` | Find mode considers only Christian or Christian-value missions | Any mission |
| `skip <names>` | Find mode skips these organizations | — |

## How it works

1. **Identity and entry check.** Finds the organization's EIN, website, email and Facebook page, and reads its newest tax return from the IRS's own e-file data. The run stops early if the group files only the 990-N postcard or if there isn't enough public information to do good work.
2. **Research.** Parallel research agents cover foundations, companies, faith and civic groups, government programs and peer grantees, plus a sweep of local foundations. A script also lists who already funds similar groups nearby, from foundations' own tax returns.
3. **Grading, merging and tax-return check.** Scripts grade each research report, rerun thin ones once and merge everything into one candidate list. Then every candidate foundation's newest IRS return is read: most family foundations fund only groups they pick themselves, and the return says so.
4. **Independent verification.** Three separate agents re-check every claim against the funder's own website or IRS return. Funders that can't be confirmed stay out of the top 5.
5. **Final review and build.** A reviewer agent audits links and argues against the top picks; a validator blocks unquoted deadlines, missing links and leftover placeholders. Then the files are built and checked.

**Ground rules built in**

- **Research only.** It never contacts the organization, a funder or anyone else.
- **You send the email.** It only drafts it.
- **Anonymous by default.** Files are signed "A local volunteer" unless you choose a sign-off, and your name is kept out of the files and their metadata.
- **Every fact has a source.** Funder rules come from the funder's own pages or tax return, and every firm deadline is backed by the funder's own words, read live. The spreadsheet's "Verified" column shows where each funder was checked.

## Costs and limits

**Typical use per run**

| | Standard | Deep |
|---|---|---|
| Time | 50 to 80 minutes | 80 to 120 minutes |
| Tavily credits | up to about 340 | up to about 900 (nearly a free month) |
| Firecrawl credits | usually 0 to 20 | usually 0 to 20 |
| Apify (optional) | about $0.30 to $0.50 | about $0.40 to $0.50 |

Find mode uses no Tavily or Firecrawl credits, and a few cents of Apify if it's connected. Claude usage is the largest cost: each research agent uses roughly 90,000 tokens just to start.

**Limits**

- It's for U.S. nonprofits that file a full Form 990 or 990-EZ.
- Funders change their rules and dates. Review everything before sending, and open each link before applying.
- IRS data runs 6 to 18 months behind, so Find mode also checks each candidate's website, Facebook page and state record before picking it.

## Troubleshooting

| What happened | What to do |
|---|---|
| The run stopped partway, for example at a Claude usage limit | In the same chat, type `continue`. The run reads its progress log and picks up where it left off. |
| "Tavily is out of credits" | Tavily's free plan refreshes monthly. Wait, or reply `go anyway` to continue on free web search (slower and thinner). |
| A service won't connect, or its sign-in expired | On the Plugins page, choose **Reconnect**. If that fails, disconnect it and connect again in a private browser window with other Claude tabs closed. |
| The plugin doesn't start | Check that it's turned on under **Your plugins** and that code execution is on, and start your message with `Use grant-research-automation`. |
| Firecrawl or TinyFish is out of credits | Nothing to do: the plugin switches to the next backup and says so in its status post. |
| The run stopped at the entry check | The organization doesn't have enough public information (for example, it files only the 990-N postcard). The status post says what's missing. |

## Repository layout

```
plugins/grant-research-automation/       the plugin
  .claude-plugin/plugin.json             plugin manifest
  .mcp.json                              connectors (Tavily, Firecrawl, TinyFish, Candid, Granted)
  skills/grant-research-automation/
    SKILL.md                             the full procedure Claude follows
    references/                          research briefs, scoring rules, lessons, Find mode
    scripts/                             Python tools: IRS readers, Find mode, merging, grading, validation, file builders
    assets/example-data.json             a complete fictional example
examples/                                sample output built from the example data
dist/grant-research-automation.plugin    the plugin as one file, for "Upload plugin"
```

Questions, problems or ideas: please open an issue.

## License

MIT. See [LICENSE](LICENSE).
