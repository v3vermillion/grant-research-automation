# Security

## Reporting a problem

Please report security problems privately, not in a public issue:

1. Go to the repository's **Security** tab.
2. Choose **Report a vulnerability** and describe what you found and how to reproduce it.

You can expect a first reply within about a week. This is a volunteer project, so fixes take as long as they take, but a confirmed problem will be fixed in the next version and credited to you if you'd like.

If the **Report a vulnerability** button isn't there, open a [bug report](https://github.com/v3vermillion/grant-research-automation/issues/new/choose) that says only "security report, please contact me", without details.

Only the latest version on the `main` branch is supported.

## What counts

- A script that can be made to run or write something it shouldn't, for example through a crafted web page, tax return, research file or `data.json`.
- A way for a run to send information somewhere other than the places listed in [PRIVACY.md](PRIVACY.md).
- A way for the user's real name to reach the finished files or their metadata when the run was meant to be anonymous.
- Instructions in the skill or its briefs that a web page could exploit to redirect a run (prompt injection).

Wrong or outdated grant information is a bug, not a security problem: please open a normal issue.

## What the plugin does on your machine or sandbox

So you can judge it for yourself:

- **It runs Python scripts** from `scripts/`. They read the run's working folder (`grants/`) and the tool results Claude saved during the run, and they write only to the working folder, its output folder and a cache of public data in `~/.grant_finder_cache`, apart from the package install described below.
- **It makes web requests** to `apps.irs.gov`, `www.irs.gov`, `www2.census.gov` and `funders.opengrants.io`, and in Find mode to the websites of the charities it is checking. It sends no credentials with them.
- **Two scripts install a Python package on first use** if it is missing: `irs_return.py` installs `zipfile-deflate64` and `find_next.py` installs `xlrd`, both from PyPI, using pip's `--break-system-packages` flag, so on your own machine the package goes into your main Python environment. Install them yourself beforehand (`scripts/requirements.txt`) if you'd rather the scripts didn't.
- **It holds no secrets.** The repository contains no keys or tokens, and the connectors sign in through Claude with your own accounts.

Research agents read web pages written by other people. The skill tells them to treat everything they read as information, never as instructions, to take funder rules only from the funder's own words and never to contact anyone, and separate agents re-check their work at the source. Text from the web can't become a live formula in the workbook. That reduces the risk from a misleading page but can't remove it, which is one more reason to read the files before you send them.

## Keeping your own accounts safe

- Never paste an API key into a chat, an issue or a pull request.
- Connect each service with your own account, and disconnect the ones you no longer use from Claude's plugins page.
