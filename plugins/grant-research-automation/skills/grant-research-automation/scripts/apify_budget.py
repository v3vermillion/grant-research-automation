#!/usr/bin/env python3
"""Keep one run's Apify spending under $0.50: agents ask here before they read pages with Apify web-fetch.

Usage: python3 -I apify_budget.py WORK_DIR AGENT_ID PAGES
  Every agent runs this before each Apify web-fetch call, or each batch of parallel calls.
  Prints "OK ..." (exit 0): make those calls. Prints "STOP ..." (exit 1): make no Apify call; the message says what to
  use instead. AGENT_ID is main, sweep, 2-AC, 2-B, 3-1 ... 3-7, V1, V2, V3 or review. A rerun keeps its agent's ID.
Main agent, at the tool check and again before launching Steps 3, 5 and 6:
  python3 -I apify_budget.py WORK_DIR --usage DOLLARS
  DOLLARS is current.monthlyUsageUsd from https://api.apify.com/v2/users/me/limits (free to read). The first call records
  the starting point. Later calls print what the run has spent; from $0.45 on, every new request gets STOP.
Report who used what:
  python3 -I apify_budget.py WORK_DIR --report

Why a script: a limit written in a brief depends on each agent counting its own reads. On Dec 26, 2026 the briefs said
"at most 40 reads"; two of eleven agents went over it, and the run cost $0.53.
How the numbers add up (measured that day): the organization's Facebook page and its last 50 posts cost $0.26; a page read
costs about $0.0017 on average (0.05-0.25 cents). So 130 reads plus Facebook come to about $0.48.
"""
import json
import os
import sys

try:
    import fcntl
except ImportError:  # Windows has no fcntl; the count still works there, only without a lock
    fcntl = None

RUN_READS = 130
PER_AGENT = {"sweep": 18, "main": 4, "review": 12}  # sweep: 10-18 city pages; review: every quoted date, read live
DEFAULT_READS = 8  # each research agent and verifier; most needed about 5
STOP_AT_USD = 0.45
INSTEAD = ("Make no more Apify calls. Read pages with WebFetch, then Tavily extract (basic), then TinyFish. For a date you "
           "couldn't read live, say so in its notes.")

if len(sys.argv) < 3:
    sys.exit(__doc__)
work, who = sys.argv[1], sys.argv[2]
if not os.path.isdir(work):
    sys.exit(f"No such run folder: {work}. Pass the run's WORK_DIR, the folder that holds status.md.")
path = os.path.join(work, "apify.json")
with open(path, "a+", encoding="utf-8") as f:
    if fcntl:
        fcntl.flock(f, fcntl.LOCK_EX)  # agents run at the same time
    f.seek(0)
    state = json.loads(f.read() or "{}")
    reads = state.setdefault("reads", {})
    code = 0
    if who == "--report":
        used = ", ".join(f"{k} {v}" for k, v in sorted(reads.items())) or "none"
        msg = f"Apify reads: {sum(reads.values())} of {RUN_READS} ({used}); last known spend ${state.get('spent', 0):.2f}"
    elif who == "--usage":
        now = float(sys.argv[3].lstrip("$"))
        state.setdefault("start_usd", now)
        state["spent"] = max(0.0, now - state["start_usd"])
        state["closed"] = state["spent"] >= STOP_AT_USD
        msg = f"Apify spend this run: ${state['spent']:.2f} of $0.50, {sum(reads.values())} of {RUN_READS} reads handed out. " + (
            "CLOSED: agents now get STOP and use the free routes." if state["closed"] else "Open.")
    else:
        try:
            n = int(sys.argv[3])
        except (IndexError, ValueError):
            n = 0
        if n < 1:
            sys.exit(f"Say how many pages: apify_budget.py {work} {who} 3")
        left_agent = PER_AGENT.get(who, DEFAULT_READS) - reads.get(who, 0)
        left_run = RUN_READS - sum(reads.values())
        left = max(0, min(left_agent, left_run))
        if state.get("closed"):
            code, msg = 1, "STOP: this run has reached its Apify spending limit. " + INSTEAD
        elif left == 0:
            code, msg = 1, f"STOP: {'you have' if left_agent <= 0 else 'this run has'} no Apify reads left. " + INSTEAD
        elif n > left:
            code, msg = 1, f"STOP: you asked for {n} but only {left} left. Pick the {left} that matter most (dates you will quote) and ask again."
        else:
            reads[who] = reads.get(who, 0) + n
            msg = f"OK: make {n} Apify read{'s' if n > 1 else ''}. {who} has {left_agent - n} left after this; the run has {left_run - n}."
    f.seek(0)
    f.truncate()
    json.dump(state, f, indent=1)
print(msg)
sys.exit(code)
