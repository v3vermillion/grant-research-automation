# Grant Research Automation (plugin)

One skill, `grant-research-automation`, with connectors for Tavily, Firecrawl, TinyFish, Candid and Granted. It builds a researched, fact-checked grant prospect list for a U.S. nonprofit from public sources: a spreadsheet, a one-page PDF, an optional print packet and a draft email for you to send.

## Install

In Claude on the web or the desktop app, open the [plugins page](https://claude.ai/customize/plugins), choose **Add** › **Add marketplace** and enter `https://github.com/v3vermillion/grant-research-automation`.

In Claude Code 2.1.292 or later, from your terminal:

```
claude plugin install grant-research-automation --marketplace v3vermillion/grant-research-automation
```

## Use

Start a run in a new chat:

```
Use grant-research-automation for Example Community Pantry, Springfield IL. Go.
```

Or leave the name out (`Use grant-research-automation. Go.`) and Find mode picks a U.S. charity that most needs a grant list.

Before the first run, turn on code execution in Claude (Settings › Capabilities), let it reach the public-data sites the scripts read, and connect each service with your own free account. Apify is an optional extra connector.

## More

- Setup steps, options, costs and troubleshooting: [the main README](https://github.com/v3vermillion/grant-research-automation#readme)
- Privacy: [what goes where](https://github.com/v3vermillion/grant-research-automation/blob/main/PRIVACY.md)
- What's inside: `skills/grant-research-automation/SKILL.md` is the procedure Claude follows; `references/` holds the research briefs, scoring rules and lessons; `scripts/` holds the Python tools (`scripts/requirements.txt` lists their packages).

MIT licensed. Not affiliated with Anthropic, the IRS or any of the services it connects to.
