# Changelog

Notable changes to the plugin. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/). The version here always matches `plugin.json` and `marketplace.json`.

## [1.1.1] - 2026-12-26

Documentation, packaging and tests, plus one fix. Apart from that fix, runs behave the same as in 1.1.0.

### Added

- `scripts/requirements.txt`: the Python packages the scripts use, for people running the plugin in Claude Code on their own machine.
- A privacy statement ([PRIVACY.md](PRIVACY.md)), linked from the plugin manifest.
- Offline tests for the scripts, and a check on every pull request that the tests pass and that `dist/` matches the plugin folder.
- A sample print packet in `examples/`, next to the sample spreadsheet and one-page summary.
- Contributing guide, security policy, code of conduct, and issue and pull request templates.

### Fixed

- An unreachable IRS site is no longer mistaken for "no return posted yet". `irs_return.py` now marks those records `"unreachable": true`, names the address it couldn't reach and exits 2; `irs_check.py` stops with the same message when no return could be read, and `shortlist.py` gives the real reason. `SKILL.md` already told a run what to do in this case, but the script never signalled it.
- `peer_funders.py` and `check_site.py`: usage notes now match what the scripts do (peers within a tenth to ten times the revenue; no `--save` option).

### Changed

- `SKILL.md`: the options table lists `skip <names>` for Find mode, and the "IRS site unreachable" row names the message to look for.
- README: says which Claude plans can run the research agents, lists the four public-data sites the scripts read and where to allow them, explains what Find mode screens, and shows the sample output.
- `find_next.py`: its description now says what it screens. Without `--any-faith` it keeps Christian missions only; the skill passes `--any-faith` unless the request says "christian".
- `dist/grant-research-automation.plugin` is now built by `tools/build_dist.py`, so the same source always gives the same file.

## [1.1.0] - 2026-12-26

### Added

- **Find mode.** With no organization named, the plugin screens IRS and Census data for the charity that most needs a grant list, checks it on the web and posts the pick (`find_next.py`, `shortlist.py`, `funders.py`, `check_site.py`, `references/finder.md`).
- **Free IRS return reader.** `irs_return.py` reads any organization's newest e-filed return from the IRS's own data, and `irs_check.py` reads the return of every candidate that has an EIN before scoring, so "preselected only" foundations are caught.
- **Peer funders.** `peer_funders.py` lists who already funds similar groups nearby, from foundations' tax returns.
- **Optional Apify reads** for an organization's Facebook page and posts and for live page reads, with a spending cap on each call.

### Changed

- The workbook column "How sure" is now "Verified".
- Firecrawl is used only for tax returns the IRS hasn't published yet.
- The gate requires the tax-return check, or a note that IRS data was unreachable.

## [1.0.0] - 2026-12-19

First release: one line builds a verified grant prospect list for a named U.S. nonprofit.

### Added

- The seven-step procedure in `SKILL.md`: identity and entry check; foundation research and a funder sweep; research reports, graded as they land; merging and scoring; independent verification; final review, gate and build; handoff.
- Deliverables: a workbook, a one-page PDF summary, an optional print packet and a draft handoff email.
- Scripts that grade research, merge it, validate the data, gate the build and check the finished files.
- Connectors for Tavily, Firecrawl, TinyFish, Candid and Granted.

### Changed (same day, after release)

- Funders that require an audit the organization doesn't have go on the watch list instead of the prospect list.
- An organization that doesn't publish annual numbers served no longer stops a run.
- The "A free gift from ..." subtitle follows the chosen sign-off.
- The workbook's Effort header stays readable in iPhone previews.

[1.1.1]: https://github.com/v3vermillion/grant-research-automation/compare/352235f...HEAD
[1.1.0]: https://github.com/v3vermillion/grant-research-automation/compare/826b63e...352235f
[1.0.0]: https://github.com/v3vermillion/grant-research-automation/commit/2599a08
