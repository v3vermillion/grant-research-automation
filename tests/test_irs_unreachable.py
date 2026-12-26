"""When the IRS site can't be reached, the scripts must say so, not report "no return posted yet"."""
import json
import os
import subprocess
import sys

from conftest import SCRIPTS


def run_blocked(tmp_path, name, *args):
    """Run a script with an empty cache and every web request pointed at a port nothing listens on."""
    env = dict(os.environ, HOME=str(tmp_path / "home"))
    for var in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        env[var] = "http://127.0.0.1:9"
    for var in ("NO_PROXY", "no_proxy"):
        env.pop(var, None)
    (tmp_path / "home").mkdir(exist_ok=True)
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, name), *map(str, args)],
                          capture_output=True, text=True, env=env, timeout=120)


def test_irs_return_reports_an_unreachable_site(tmp_path):
    p = run_blocked(tmp_path, "irs_return.py", "34-1234567")
    assert p.returncode == 2
    assert "DATA SOURCE UNREACHABLE" in p.stderr and "apps.irs.gov" in p.stderr
    record = json.loads(p.stdout.strip().splitlines()[-1])
    assert record["found"] is False and record["unreachable"] is True
    assert "not checked" in record["note"]


def test_irs_check_stops_when_no_return_could_be_read(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    merged = {"groups": [{"funder": "Example Fund", "versions": [{"funder": "Example Fund", "ein": "34-1234567"}]}]}
    (work / "merged.json").write_text(json.dumps(merged), encoding="utf-8")
    p = run_blocked(tmp_path, "irs_check.py", work, "--state", "OH", "--keywords", "food")
    assert p.returncode == 2
    assert "DATA SOURCE UNREACHABLE" in p.stderr
    assert not (work / "irs.md").exists(), "a table of 'not posted yet' rows would hide that nothing was checked"
