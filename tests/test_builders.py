"""Build the three deliverables from the example data and check them the way a run does."""
import glob
import json
import os
import re

import openpyxl
import pytest

from conftest import EXAMPLE, ROOT, run_script


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    for builder in ("build_workbook.py", "build_onepager.py", "build_print_packet.py"):
        result = run_script(builder, EXAMPLE, out)
        assert result.returncode == 0, result.stderr
    return out


def only(folder, pattern):
    matches = glob.glob(os.path.join(str(folder), pattern))
    assert len(matches) == 1, matches
    return matches[0]


def pdf_pages(path):
    with open(path, "rb") as fh:
        return len(re.findall(rb"/Type\s*/Page[^s]", fh.read()))


def test_workbook_has_the_six_tabs(built):
    wb = openpyxl.load_workbook(only(built, "*.xlsx"))
    assert wb.sheetnames == ["Start Here", "Top 5", "All 8 Prospects", "More Leads", "2027 Calendar", "Application Kit"]


def test_workbook_lists_every_prospect(built):
    with open(EXAMPLE, encoding="utf-8") as fh:
        names = [p["name"] for p in json.load(fh)["prospects"]]
    ws = openpyxl.load_workbook(only(built, "*.xlsx"))["All 8 Prospects"]
    cells = {str(c.value) for row in ws.iter_rows() for c in row if c.value}
    assert all(name in cells for name in names)


def test_one_pager_is_exactly_one_page(built):
    assert pdf_pages(only(built, "*One-Page Summary.pdf")) == 1


def test_print_packet_is_built(built):
    assert pdf_pages(only(built, "*Print Packet.pdf")) > 1


def test_outputs_pass_the_anonymity_check(built):
    result = run_script("check_outputs.py", built, "--sender", "A local volunteer")
    assert result.returncode == 0, result.stdout


def test_output_check_catches_a_name_in_the_files(built):
    result = run_script("check_outputs.py", built, "--forbid", "Example Community Pantry")
    assert result.returncode == 1
    assert "found inside" in result.stdout


def test_output_check_catches_a_wrong_author(built):
    result = run_script("check_outputs.py", built, "--sender", "Somebody Else")
    assert result.returncode == 1
    assert "not the sign-off" in result.stdout


def test_committed_examples_match_a_fresh_build(built):
    """examples/ is what the README shows people, so it must be what the plugin builds today."""
    fresh = openpyxl.load_workbook(only(built, "*.xlsx"))
    shown = openpyxl.load_workbook(only(os.path.join(ROOT, "examples"), "*.xlsx"))
    assert shown.sheetnames == fresh.sheetnames
    for name in fresh.sheetnames:
        a = [[c.value for c in row] for row in fresh[name].iter_rows()]
        b = [[c.value for c in row] for row in shown[name].iter_rows()]
        assert a == b, f"examples/ workbook differs on the '{name}' tab; run: python3 tools/build_examples.py"
    for pattern in ("*One-Page Summary.pdf", "*Print Packet.pdf"):
        assert pdf_pages(only(os.path.join(ROOT, "examples"), pattern)) == pdf_pages(only(built, pattern))
