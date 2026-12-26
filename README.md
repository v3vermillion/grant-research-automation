# Grant Research Automation

[![Tests](https://github.com/v3vermillion/grant-research-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/v3vermillion/grant-research-automation/actions/workflows/ci.yml)
[![Version 1.1.2](https://img.shields.io/badge/version-1.1.2-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A free, open-source [Claude plugin](https://claude.com/docs/plugins/overview) that builds a researched, fact-checked grant prospect list for a U.S. nonprofit from public sources. It was made for volunteers who want to give a small nonprofit a no-strings gift: a short list of funders that actually fit, with deadlines, amounts, how to apply and ready-to-use text.

```
Use grant-research-automation for Example Community Pantry, Springfield IL. Go.
```

That one line runs the whole process, start to finish, without questions. Not sure who to help? Leave the name out and the plugin looks for a small U.S. charity whose public records show it most needs a grant list:

```
Use grant-research-automation. Go.
```

<p align="center">
  <a href="examples/"><img src="docs/images/example-one-page-summary.png" alt="Sample one-page summary: an urgent first step, the top 5 funders with amounts, dates and first steps, and the next two months of deadlines" width="520"></a>
</p>
<p align="center"><em>The one-page summary from <a href="examples/">the sample output</a>. Everything in the sample is made up.</em></p>

## Contents

- [What you get](#what-you-get)
- [Quick start](#quick-start)
- [Requirements](#requirements)
- [Install](#install)
- [Connect the services](#connect-the-services)
- [Use it](#use-it)
- [How it works](#how-it-works)
- [How well it works](#how-well-it-works)
- [Costs and limits](#costs-and-limits)
- [Privacy and safety](#privacy-and-safety)
- [Troubleshooting](#troubleshooting)
- [Repository layout](#repository-layout)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

## What you get

- **A spreadsheet** with a Start Here tab, the top 5 funders, every prospect, more leads to watch, a 12-month calendar and an Application Kit of ready-to-paste text
- **A one-page PDF summary** of the top 5 and the next two months of deadlines
- **An optional print packet** for organizations without an email address
- **A draft handoff email** for you to review and send yourself

![Sample workbook, Top 5 tab: funder, typical amount, next date, why it fits, first step and a link for each](docs/images/example-workbook-top-5.png)

See [`examples/`](examples/) for all three sample files. The example organization, funders and people are made up, and the links go to example addresses (apart from one to ProPublica's nonprofit search).

## Quick start

Setup takes about 15 minutes, once.

1. **Turn on code execution in Claude.** In Claude on the web or the desktop app, open Settings › Capabilities and turn on **Code execution and file creation** (called **Create and edit files** in the newer Settings layout). Turn on **Allow network egress** too, so the plugin's scripts can read IRS and Census data ([details](#network-access-for-the-scripts)).
2. **Create free accounts** with [Tavily](https://www.tavily.com/), [Firecrawl](https://www.firecrawl.dev/), [TinyFish](https://www.tinyfish.ai/) and [Candid](https://candid.org/). Granted needs no account. Apify is optional (see [Requirements](#requirements)).
3. **Install the plugin.** Open the [plugins page](https://claude.ai/customize/plugins), choose **Add** › **Add marketplace**, and enter `https://github.com/v3vermillion/grant-research-automation`.
4. **Connect the services.** Open the plugin on the plugins page and connect each service, signing in with the accounts from step 2. Claude also asks the first time a service is needed.
5. **Start a run.** Open a new chat and type:
   `Use grant-research-automation for <organization name>, <city and state>. Go.`
6. **Review and send.** When the files arrive (usually in 50 to 80 minutes), read them, then send the email yourself. The plugin never sends anything.

## Requirements

### Claude

The plugin installs on every Claude plan, on the web and in the desktop app. A full run needs two things from Claude:

- **Code execution**, turned on in Settings › Capabilities (Quick start, step 1).
- **Background agents.** A run starts 12 to 19 research agents over about an hour. Claude runs agents in Cowork and in the combined chat-and-Cowork experience, which are on paid plans (Pro, Max and Ultra; Team and Enterprise where an owner has turned it on), and in Claude Code. See Anthropic's [plugin support table](https://claude.com/docs/plugins/platform-support) for what each app loads.

A run is long, so a plan with higher usage limits helps. On Team and Enterprise plans, an owner may need to allow plugins, these connectors and the network access below.

### Services

The plugin connects to these with your own accounts:

| Service | What it's used for | Account | Free tier |
|---|---|---|---|
| [Tavily](https://www.tavily.com/) | Main web search and page reading | Required | 1,000 credits a month |
| [Firecrawl](https://www.firecrawl.dev/) | Backup for tax returns the IRS hasn't posted yet | Recommended | 1,000 credits a month. In testing, the connector also hit a smaller daily cap that reset the next day |
| [TinyFish](https://www.tinyfish.ai/) | Backup for page reading and tax returns | Recommended | Search and page reading are free within rate limits; browser runs use starter credits |
| [Candid](https://candid.org/) | Nonprofit lookups, grant counts and "accepts applications" flags | Recommended | Free account |
| [Granted](https://grantedai.com/) | Foundation profiles and name lookups | None needed | Free; a free account raises the usage limit |
| [Apify](https://apify.com/) | Facebook page details and recent posts, and live page reads | Optional | $5 of usage a month; a run uses about $0.30 to $0.50 |

Free tiers change. The figures above were checked against each service's pricing page in December 2026.

### Network access for the scripts

Besides the connectors, the plugin's Python scripts download free public data straight from four sites. No account or key is involved: these are ordinary requests for public files and pages, and the only identifier in them is an organization's tax ID (EIN).

| Site | What the scripts read there |
|---|---|
| `apps.irs.gov` | E-filed tax returns (Form 990, 990-EZ and 990-PF), one return at a time |
| `www.irs.gov` | The exempt-organization master file and yearly financial extracts |
| `www2.census.gov` | County poverty estimates and the ZIP-to-county table |
| `funders.opengrants.io` | A public index of foundation grants, built from foundations' tax returns |

Two more kinds of request can happen. The first time a script needs one of two small Python packages (`xlrd`, `zipfile-deflate64`) it installs it from PyPI, which Claude allows by default. In Find mode, a script also opens the public website of each charity it is checking; if that is blocked, Claude's own web tools read the site instead.

Where to allow them:

- **Claude on the web or desktop:** Settings › Capabilities › **Allow network egress**. If your settings limit code execution to package managers only, add the four sites to the allowed domains. On Team and Enterprise plans an owner does this in Organization settings › Capabilities ([Anthropic's guide](https://support.claude.com/en/articles/12111783-create-and-edit-files-with-claude)).
- **Claude Code:** the scripts use your machine's own network, so there is nothing to set.

If `apps.irs.gov` can't be reached, a run for a named organization still finishes: it reads tax returns through Firecrawl, TinyFish or Granted instead, goes without the peer-funder leads, and records "IRS check: unavailable" in its progress log. To get the IRS check, allow the sites and start the run again.

Find mode stops and names the site if it can't reach `www.irs.gov` or `www2.census.gov`. Without `apps.irs.gov` or `funders.opengrants.io` it carries on, but skips the donated-goods correction or the funder test and says so next to each candidate.

## Install

### Claude on the web or desktop

Open the [plugins page](https://claude.ai/customize/plugins) and choose **Add**, then either:

- **Add marketplace** and enter `https://github.com/v3vermillion/grant-research-automation` (updates arrive automatically), or
- **Upload plugin** and choose [`dist/grant-research-automation.plugin`](dist/grant-research-automation.plugin), downloaded from this repository.

Make sure the plugin is turned on in your list of plugins. Anthropic doesn't review plugins added this way, so read what you install: [`SKILL.md`](plugins/grant-research-automation/skills/grant-research-automation/SKILL.md) is the main procedure, in plain English, and the folders beside it hold the research briefs, scoring rules and scripts.

### Claude Code

In Claude Code 2.1.292 or later, from your terminal:

```
claude plugin install grant-research-automation --marketplace v3vermillion/grant-research-automation
```

On older versions, add the marketplace first, inside a session:

```
/plugin marketplace add v3vermillion/grant-research-automation
/plugin install grant-research-automation@grant-research-automation
```

Then run `/mcp` and sign in to each service. The scripts need Python 3.10 or later and four packages:

```
pip install openpyxl reportlab xlrd zipfile-deflate64
```

## Connect the services

The plugin brings connectors for Tavily, Firecrawl, TinyFish, Candid and Granted. To connect one, open the plugin on the plugins page, select the service, choose **Connect** and sign in. Claude also prompts you the first time a run needs a service you haven't connected.

**Make sure each connector uses your own account.** Some sign-in flows can create a new account under a private-relay email address that you can't sign in to on the service's website. If that happens with Tavily, connect it with your own API key instead:

1. Sign in at [tavily.com](https://www.tavily.com/) and copy your API key from the dashboard.
2. On the plugins page, choose **Add** › **Add custom connector** and enter `https://mcp.tavily.com/mcp/?tavilyApiKey=<your key>`. (The Free Claude plan allows one custom connector.)

The plugin finds Tavily under any connector name. Never paste an API key into a chat.

**Apify (optional).** The plugin doesn't include an Apify connector. If you want it, add [Apify's own connector](https://mcp.apify.com/) in Claude's connector settings. It reads an organization's Facebook page and recent posts (the page sometimes lists an email the website doesn't, and thank-you posts name current supporters) and reads web pages live. Without it, the plugin uses Tavily for those jobs. Each run checks your Apify balance, caps what each Facebook read may spend and counts page reads for all agents together, stopping them as spending nears $0.50.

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

**Find mode** works in three passes, and the first two cost nothing:

1. **Data screen.** It scores U.S. 501(c)(3) charities from IRS and Census files on need: county poverty, months of cash on hand, deficits and falling revenue. It looks at groups that serve people directly (food, shelter, recovery, clinics, emergency aid), file a Form 990 or 990-EZ and report roughly $100,000 to $2.5 million a year. Schools, hospitals, foundations and chapters of large national organizations are left out.
2. **Funder test.** It corrects food pantries for donated food (which inflates their revenue), then checks how many foundations already fund each candidate. Well-funded groups drop out; groups with few or no foundation funders move up.
3. **Web checks.** It checks the strongest candidates in order (website or Facebook page, public email, direct service, recent dated activity, no closure notice) and posts the first one that passes every check, with the line that starts its run.

It normally uses no Tavily or Firecrawl credits. Add `find and run` to go straight into the research.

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
| `ask me first` | Ask five setup questions after the entry check, before research | No questions |
| `go anyway` | Run even if Tavily is out of credits or not connected, on free web search | Stop and say so |
| *(no organization name)* | Find mode: pick an organization that most needs a list | — |
| `find and run` | Find mode, then a full run for the pick | Find only |
| `christian` | Find mode considers only Christian or Christian-value missions | Any mission |
| `skip <names>` | Find mode skips these organizations | — |

## How it works

```mermaid
flowchart TD
    A(["Your one line"]) --> B["1 · Identity and entry check"]
    B -->|"too little public information"| X(["Stops and says what's missing"])
    B --> C["2 · Research: parallel agents, a local-foundation sweep, peer funders"]
    C --> D["3 · Grading, merging and a tax-return check of every candidate"]
    D --> E["4 · Independent verification by three fact-check agents"]
    E --> F["5 · Final review, then scripts gate the build"]
    F --> G(["Spreadsheet, PDFs and a draft email for you to review and send"])
```

1. **Identity and entry check.** Finds the organization's EIN, website, email and Facebook page, and reads its newest tax return from the IRS's own e-file data. The run stops early if the group has no full Form 990 or 990-EZ from the last two years (for example, it files only the 990-N postcard), if two organizations could match the name, if basic public information is missing (a page describing its programs, a way to contact it, a clear service area), or if this first check finds the group is unlikely to benefit from a grant list.
2. **Research.** Parallel research agents cover foundations, companies, faith and civic groups, government programs and peer grantees, plus a sweep of local foundations. A script also lists who already funds similar groups nearby, from foundations' own tax returns.
3. **Grading, merging and tax-return check.** A script grades each research report (a thin one is rerun once) and another merges everything into one candidate list. Then the newest IRS return of every candidate that has a tax ID is read: most family foundations fund only groups they pick themselves, and the return says so.
4. **Independent verification.** Three separate agents re-check every claim against the funder's own website or IRS return. Funders that can't be confirmed stay out of the top 5.
5. **Final review and build.** A reviewer agent audits links and argues against the top picks; a validator blocks any firm date the funder's own words don't back, missing links and leftover placeholders; a gate script lists any step that hasn't left its output, and nothing is built until it passes. Then the files are built and checked.

The main procedure is one readable file, [`SKILL.md`](plugins/grant-research-automation/skills/grant-research-automation/SKILL.md), with Find mode, the research briefs, scoring rules and lessons from earlier runs in [`references/`](plugins/grant-research-automation/skills/grant-research-automation/references/).

**Ground rules built in**

- **Research only.** It never contacts the organization, a funder or anyone else.
- **You send the email.** It only drafts it.
- **Anonymous by default.** Files are signed "A local volunteer" unless you choose a sign-off, and your name is kept out of the files and their metadata.
- **Every fact has a source.** Funder rules come from the funder's own pages or tax return, and every firm deadline is backed by the funder's own words, read live. The spreadsheet's "Verified" column shows where each funder was checked.

## How well it works

The author's test notes, from December 2026, are recorded in [`SKILL.md`](plugins/grant-research-automation/skills/grant-research-automation/SKILL.md) and [`lessons.md`](plugins/grant-research-automation/skills/grant-research-automation/references/lessons.md):

- A blind run against a hand-verified list for a real food pantry found 9 of its 12 known funders. The misses led to fixes in the research briefs and scripts.
- The IRS return reader matched the raw return text on 30 of 30 randomly chosen foundation returns. 23 of those 30 foundations give only to groups they pick themselves, which is why every candidate's return is now read.
- The peer-funder script found 4 of the 12 funders on that hand-verified list, including the top two, plus an open foundation the list had missed.
- In a backtest, Find mode ranked a past hand-picked organization first.

These are a small number of tests by one person, not a benchmark. Treat every list as a well-sourced first draft: a person still has to read it before it goes anywhere.

## Costs and limits

**Typical use per run**

| | Standard | Deep |
|---|---|---|
| Time | 50 to 80 minutes | 80 to 120 minutes |
| Agents in total (research, verification, review) | 12 to 14 | 16 to 19 |
| Tavily credits | up to about 340 | up to about 900 (nearly a free month) |
| Firecrawl credits | usually 0 to 20, capped at about 100 | usually 0 to 20, capped at about 100 |
| Apify (optional) | about $0.30 to $0.50 | about $0.40 to $0.50 |

Find mode normally uses no Tavily or Firecrawl credits, and a few cents of Apify if it's connected. Claude usage is the largest cost: each agent uses roughly 90,000 tokens just to start.

**Limits**

- It's for U.S. nonprofits that file a full Form 990 or 990-EZ.
- It finds and checks prospects. It doesn't write applications, and no list guarantees a grant.
- Funders change their rules and dates. Review everything before sending, and open each link before applying.
- IRS data runs 6 to 18 months behind, so Find mode also looks for recent, dated activity on each candidate's website or Facebook page (or in news or its state record) before picking it.
- Find mode ranks by what public records show. It can't see private facts, such as a grant that's about to arrive.

## Privacy and safety

- **There is no server.** The plugin is instructions and scripts that run inside your own Claude session. The author receives nothing from your runs.
- **What leaves your session** is what a researcher would type into a search box: the organization's name and location, funder names and web addresses, sent to Claude and to the services you connect, under their own terms.
- **It works from public information** about organizations and funders, and it never contacts anyone.
- **Your name stays out** of the files unless you choose a sign-off, and scripts check the files, page by page, and their metadata for it before delivery.

[PRIVACY.md](PRIVACY.md) has the full picture, including what the scripts download and cache. To report a security problem, see [SECURITY.md](SECURITY.md).

## Troubleshooting

| What happened | What to do |
|---|---|
| The run stopped partway, for example at a Claude usage limit | In the same chat, type `continue`. The run reads its progress log and picks up where it left off. |
| "Tavily isn't connected" | Connect Tavily on the plugin's page (in Claude Code, run `/mcp`), then start a new chat. Or reply `go anyway` to continue on free web search (slower and thinner). |
| "Tavily is out of credits" | Tavily's free plan refreshes monthly. Wait, or reply `go anyway` to continue on free web search (slower and thinner). |
| A service won't connect, or its sign-in expired | On the plugins page, choose **Reconnect**. If that fails, disconnect it and connect again in a private browser window with other Claude tabs closed. |
| The plugin doesn't start | Check that it's turned on in your list of plugins and that code execution is on, and start your message with `Use grant-research-automation`. |
| The run reports "DATA SOURCE UNREACHABLE" or "IRS check: unavailable" | The scripts couldn't reach a public-data site. Allow the four sites under [Network access for the scripts](#network-access-for-the-scripts), then start the run again. |
| Firecrawl or TinyFish is out of credits | Nothing to do: the plugin switches to the next backup. |
| The run stopped at the entry check | Basic public information is missing (for example, the group files only the 990-N postcard), two organizations match the name, or the first check found the group unlikely to benefit from a list. The message says what's missing and what would unblock it. |
| A connector was just added but the run can't see it | Start a new chat. A chat keeps the list of tools it started with. |

Something else? [Open an issue](https://github.com/v3vermillion/grant-research-automation/issues/new/choose) and include the status post, without any API keys.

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
.claude-plugin/marketplace.json          lets Claude install the plugin from this repository
dist/grant-research-automation.plugin    the plugin as one file, for "Upload plugin"
examples/                                sample output built from the example data
docs/images/                             the screenshots in this README
tests/                                   offline tests for the scripts
tools/                                   rebuild dist/ and examples/
```

## Development

The scripts are plain Python and the tests run offline, with no accounts or credits.

```
pip install -r requirements-dev.txt
python -m pytest                    # run the tests
python tools/build_examples.py      # rebuild examples/ from the fictional example data
python tools/build_dist.py          # rebuild dist/ after any change under plugins/
claude plugin validate .            # optional: check the manifests with Claude Code
```

To try a change without installing anything, load the plugin folder for one Claude Code session with `claude --plugin-dir plugins/grant-research-automation`.

## Contributing

Bug reports, funder rules that tripped a run, and fixes are all welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

Please don't post a real nonprofit's finished list, or anyone's contact details, in an issue.

## License

MIT. See [LICENSE](LICENSE).

This is an independent volunteer project. It isn't affiliated with or endorsed by Anthropic, the IRS, the U.S. Census Bureau or any of the services it connects to, and nothing it produces is legal, tax or financial advice.
