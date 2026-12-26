"""Reading tax returns: pick the right form, and when a site can't be reached say so instead of "nothing found"."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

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


INDEX_HEADER = "RETURN_ID,FILING_TYPE,EIN,TAX_PERIOD,SUB_DATE,TAXPAYER_NAME,RETURN_TYPE,DLN,OBJECT_ID,XML_BATCH_ID\n"


def seed_index(tmp_path, rows):
    """Put small IRS index files in the scripts' cache, so nothing has to be downloaded to find a return."""
    cache = tmp_path / "home" / ".grant_finder_cache" / "efile"
    cache.mkdir(parents=True, exist_ok=True)
    year = time.gmtime().tm_year
    for y in (year, year - 1, year - 2):
        body = "".join(f"1,EFILE,{ein},{period},2026,EXAMPLE FUND,{form},1,{obj},{y}_TEOS_XML_01A\n"
                       for yy, ein, period, form, obj in rows if yy == y)
        (cache / f"index_{y}.csv").write_text(INDEX_HEADER + body, encoding="utf-8")
    return year


def load_reader(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    spec = importlib.util.spec_from_file_location("irs_return_under_test", os.path.join(SCRIPTS, "irs_return.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_990t_is_never_read_in_place_of_the_real_return(tmp_path, monkeypatch):
    year = time.gmtime().tm_year
    seed_index(tmp_path, [(year, "111111111", f"{year - 1}12", "990PF", "100"), (year, "111111111", f"{year - 1}12", "990T", "900"),
                          (year, "222222222", f"{year - 1}12", "990T", "901"), (year - 1, "222222222", f"{year - 2}12", "990PF", "50")])
    reader = load_reader(tmp_path, monkeypatch)
    assert reader.find("111111111")[1]["RETURN_TYPE"] == "990PF"
    key, row, found_year = reader.find("222222222")
    assert (row["RETURN_TYPE"], found_year) == ("990PF", year - 1), "a year with only a 990-T must not hide last year's return"


def test_a_return_whose_file_cannot_be_downloaded_is_unreachable_not_missing(tmp_path):
    year = time.gmtime().tm_year
    seed_index(tmp_path, [(year, "111111111", f"{year - 1}12", "990PF", "100")])
    p = run_blocked(tmp_path, "irs_return.py", "111111111")
    assert p.returncode == 2
    assert json.loads(p.stdout)["unreachable"] is True and "DATA SOURCE UNREACHABLE" in p.stderr


def test_peer_funders_reports_an_outage_instead_of_no_funders(tmp_path):
    p = run_blocked(tmp_path, "peer_funders.py", tmp_path / "sweep", "--ein", "111111111", "--zip", "00000", "--ntee", "K3")
    assert p.returncode == 2 and "DATA SOURCE UNREACHABLE" in p.stderr
    assert not (tmp_path / "sweep" / "peers.json").exists()


def test_irs_check_handles_grants_without_amounts_and_missing_eins(tmp_path):
    """Runs irs_check.py beside a stand-in reader, so no download is needed."""
    shutil.copy(os.path.join(SCRIPTS, "irs_check.py"), tmp_path / "irs_check.py")
    record = {"ein": "111111111", "found": True, "ein_matches": True, "form": "990PF", "tax_period": "202512", "preselected_only": False,
              "application": [], "verdict": "box unticked, no application details (letter)", "grants": [{"to": "See attached | list", "amount": 0}]}
    (tmp_path / "irs_return.py").write_text(f"print({json.dumps(json.dumps(record))})", encoding="utf-8")
    merged = {"candidates": [{"funder": "Example Fund", "versions": [{"ein": "111111111"}]}, {"funder": "Unnumbered Fund", "versions": [{}]}]}
    (tmp_path / "merged.json").write_text(json.dumps(merged), encoding="utf-8")
    p = subprocess.run([sys.executable, str(tmp_path / "irs_check.py"), str(tmp_path), "--state", "OH", "--keywords", "food"],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    table = (tmp_path / "irs.md").read_text()
    assert "1 grants, no amounts given" in table and "- Unnumbered Fund" in table
