# Privacy

Grant Research Automation is a set of instructions and scripts that run inside your own Claude session. It has no server, no account system and no analytics. The author receives nothing from your runs and cannot see them.

This page says what information a run handles and where it goes.

## What a run handles

- **The organization you name** and what is public about it: its name, address, EIN, website, public contact email, programs, tax returns and board members as listed there, and, if you connect Apify, its public Facebook page and up to 50 recent posts (which can name donors and sponsors it has thanked).
- **Funders** and what is public about them: their websites, guidelines, deadlines, tax returns, and the officers and contacts named in those.
- **Your notes about past runs** (Find mode only). To avoid picking a group twice, Find mode reads whatever this Claude session can see about organizations already helped: names in your request, Claude's memory, and your Project's documents and past chats.
- **Your sign-off**, if you choose one. By default the files are signed "A local volunteer".
- **Your real name**, only if Claude already knows it from your profile or memory, and only to check that it appears in none of the files or their metadata. The plugin doesn't send it to any of the connected services.

The plugin never asks for private information about anyone, and it never contacts the organization, a funder or anyone else.

## Where information goes

| Destination | What it receives | Whose terms apply |
|---|---|---|
| Claude (Anthropic) | The whole conversation, including the files the run creates | [Anthropic's privacy policy](https://www.anthropic.com/legal/privacy) |
| Tavily, Firecrawl, TinyFish, Candid, Granted, and Apify if you connect it | Search queries and web addresses: organization and funder names, places, EINs and pages to read | Each service's own privacy policy and terms, under the account you connect |
| IRS, Census Bureau and funders.opengrants.io | Ordinary web requests for public data files, and EINs when one organization's page or return is looked up | The site's own policies |
| An organization's own website (Find mode only) | Ordinary web requests for its home page and a few linked pages | The site's own policies |
| Funder, directory, news and social sites | Page requests made by Claude's own web search and page reading, and by the connected services, while researching | Each site's own policies |
| PyPI | A package download, the first time a script needs `xlrd` or `zipfile-deflate64` | PyPI's own policies |

The scripts make no requests to the author or to this repository.

## What is stored, and where

- **Working files** (research notes, the candidate list, the finished files) are written to a `grants/` folder in the session's workspace. They stay there under Claude's own retention rules, or on your disk if you run the plugin in Claude Code.
- **Public data** the scripts download (IRS index files and extracts, Census files) is cached in `~/.grant_finder_cache` so later runs are faster. It is public IRS and Census data and holds nothing about you or your runs. Delete the folder at any time.
- **A short note in your Project.** If the chat belongs to a Claude Project, a run saves its shortlist and a one-paragraph status there.
- **Your list of organizations already helped**, if you keep one, lives in your own copy of `references/done_orgs.csv`, in Claude's memory or in your Project. It is not shared.

## Your accounts and keys

Each connector signs in with your own account, through Claude's connector screen. The plugin never sees your passwords. If you connect a service with an API key in a custom connector address, that key is stored by Claude with the connector. Don't paste keys into a chat, an issue or a pull request.

## The people in the files

The finished list can include the names and work contact details of funder staff, taken from the funders' own public pages and tax returns, and the organization's public contact email. The working notes can also hold the organization's board members and the supporters it has thanked in public posts. Treat the files as you would any document that names people: send them only to the organization they were made for.

## Questions

Open an issue at <https://github.com/v3vermillion/grant-research-automation/issues>. Please don't include a real organization's finished list or anyone's contact details.

_Last updated December 26, 2026._
