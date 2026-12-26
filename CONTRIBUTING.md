# Contributing

Thanks for helping. This plugin exists so volunteers can hand small nonprofits a grant list that is actually right, so the most useful contributions are the ones that make a run more accurate.

## Ways to help

- **Report a run that went wrong.** A wrong deadline, a funder that turned out to be closed, a broken link, a step that stalled. Use the bug report form and include the run's status post.
- **Share a funder rule that tripped a run.** The lessons in [`references/lessons.md`](plugins/grant-research-automation/skills/grant-research-automation/references/lessons.md) came from real runs: mistakes made once, and the tool routes that worked. New ones are welcome, written generically (no real organization named).
- **Fix or improve a script**, with a test.
- **Improve the instructions** for a setup step that confused you.

Please keep real people and organizations out of issues and pull requests: no finished lists, no contact details, no API keys. Describe the problem with made-up names, the way [`assets/example-data.json`](plugins/grant-research-automation/skills/grant-research-automation/assets/example-data.json) does.

## Set up

You need Python 3.10 or later.

```
git clone https://github.com/v3vermillion/grant-research-automation
cd grant-research-automation
pip install -r requirements-dev.txt
python -m pytest
```

The tests run offline in a few seconds. They need no Claude account, no service accounts and no credits.

## How the plugin is put together

| Where | What it is | When you change it |
|---|---|---|
| `plugins/grant-research-automation/skills/grant-research-automation/SKILL.md` | The procedure Claude follows, step by step | Keep it short. Claude reads all of it on every run. |
| `.../references/` | Research briefs, scoring rules, the data format, Find mode, lessons | Claude reads these when a step points to them. A brief is pasted to an agent that knows nothing else, so it must stand on its own. |
| `.../scripts/` | Python tools that do the mechanical work | Each script is a standalone command with a `Usage:` line. Standard library first: the only packages allowed are the four in `scripts/requirements.txt`. |
| `.../assets/example-data.json` | A complete fictional example of the data the builders read | Keep every name, EIN, address and link made up. |
| `dist/` and `examples/` | Built files | Never edit by hand. Rebuild them (below). |

Two rules run through the whole design, and changes should keep them:

1. **A script checks what an instruction asks for.** If a step matters, a script should fail when it's skipped (`gate.py`) or done badly (`grade_fragment.py`, `validate_data.py`, `check_outputs.py`).
2. **A funder's own words beat everything else.** Rules, amounts and dates come from the funder's site or tax return, quoted. Grant databases are leads.

## Making a change

1. Create a branch.
2. Make the change, and add or update a test in `tests/` when you touch a script.
3. Run the checks:

   ```
   python -m pytest
   ruff check --select E9,F63,F7,F82 .
   ```

4. If you changed anything under `plugins/`, rebuild the packaged plugin, and the sample files if the builders or the example data changed:

   ```
   python tools/build_dist.py
   python tools/build_examples.py
   ```

5. Add a line to [CHANGELOG.md](CHANGELOG.md) under a new version heading, and set the same version in `plugins/grant-research-automation/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` and the badge at the top of the README. Bump the last number for fixes and wording, the middle number for new abilities.
6. Open a pull request that says what changed and how you tested it.

The pull request check runs the same tests and fails if `dist/` doesn't match the plugin folder.

## Testing a change in Claude

Scripts can be tested offline, but a change to `SKILL.md` or a brief can only be judged by a run. To load your working copy for one Claude Code session:

```
claude --plugin-dir plugins/grant-research-automation
```

A full run takes about an hour and uses search credits, so say in the pull request whether you ran one, and on what kind of organization (without naming it).

## Style

- Plain words. The people who use this are volunteers, and the people who receive its files run small nonprofits.
- Say what a thing does and what happens when it fails.
- No real organizations, funders or people in the example data, sample files or tests, and no real organization you ran the plugin for anywhere. (A few script notes name real funders where a recorded test result needs them; their details come from public IRS returns.)

## Code of conduct

Everyone taking part is expected to follow the [code of conduct](CODE_OF_CONDUCT.md).

## License

By contributing, you agree that your contribution is released under the [MIT License](LICENSE).
