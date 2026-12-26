"""Shared helpers for the tests. Every test here runs offline: no network, no accounts, no credits."""
import copy
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, "plugins", "grant-research-automation")
SKILL = os.path.join(PLUGIN, "skills", "grant-research-automation")
SCRIPTS = os.path.join(SKILL, "scripts")
EXAMPLE = os.path.join(SKILL, "assets", "example-data.json")


def run_script(name, *args):
    """Run one of the skill's scripts the way a run does and return the finished process."""
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, name), *map(str, args)],
                          capture_output=True, text=True)


@pytest.fixture
def example():
    """A fresh copy of the fictional example data that a test can change."""
    with open(EXAMPLE, encoding="utf-8") as fh:
        return copy.deepcopy(json.load(fh))


@pytest.fixture
def write_json(tmp_path):
    def _write(name, data):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
        return path
    return _write
