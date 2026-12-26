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


def test_long_notes_wrap_and_long_funder_names_fit(tmp_path):
    with open(EXAMPLE, encoding="utf-8") as fh:
        data = json.load(fh)
    note = "Update the numbers before sending, and keep them the same as on the latest return. " * 4
    data["kit_texts"][0]["note"] = note
    data["calendar"][0].update(who="Southwest Example Development Corporation Neighborhood Assistance", what="Call")
    path = tmp_path / "data.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert run_script("build_workbook.py", path, tmp_path).returncode == 0
    wb = openpyxl.load_workbook(only(tmp_path, "*.xlsx"))
    kit = wb["Application Kit"]
    cell = next(c for row in kit.iter_rows() for c in row if c.value == note)
    assert cell.alignment.wrap_text and kit.row_dimensions[cell.row].height >= 3 * 14
    assert any(cell.coordinate in merged for merged in kit.merged_cells.ranges)
    cal = wb["2027 Calendar"]
    row = next(c.row for r in cal.iter_rows() for c in r if c.value == data["calendar"][0]["who"])
    assert cal.row_dimensions[row].height >= 3 * 14  # the name takes three lines in that column


def test_no_file_claims_a_partner_already_knows_the_organization(built):
    wb = openpyxl.load_workbook(only(built, "*.xlsx"))
    text = " ".join(str(c.value) for ws in wb for row in ws.iter_rows() for c in row if c.value)
    assert "already know" not in text


def build(data, folder, *builders):
    path = folder / "data.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    out = folder / "out"
    return out, [run_script(b, path, out) for b in builders]


def test_output_check_reads_the_text_on_pdf_pages(example, tmp_path):
    example["prospects"][0]["first"] = "Ask Zebulon Quackenbush about the form."
    out, _ = build(example, tmp_path, "build_onepager.py", "build_print_packet.py")
    result = run_script("check_outputs.py", out, "--forbid", "zebulon quackenbush")
    assert result.returncode == 1 and result.stdout.count("found inside") == 2


def test_output_check_fails_on_a_missing_or_empty_folder(tmp_path):
    assert run_script("check_outputs.py", tmp_path).returncode == 1
    assert run_script("check_outputs.py", tmp_path / "nowhere").returncode == 1


def test_a_summary_that_needs_two_pages_is_an_error(example, tmp_path):
    for p in example["prospects"][:5]:
        p["first"] += " Then call the office and ask for the program officer." * 9
    out, results = build(example, tmp_path, "build_onepager.py")
    assert results[0].returncode == 1 and "second page" in results[0].stderr
    assert run_script("check_outputs.py", out).returncode == 1


def test_text_that_looks_like_a_formula_stays_text(example, tmp_path):
    text = '=HYPERLINK("https://www.example.org","Apply here")'
    example["prospects"][0]["watch"] = text
    out, _ = build(example, tmp_path, "build_workbook.py")
    wb = openpyxl.load_workbook(only(out, "*.xlsx"))
    cells = [c for ws in wb for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=")]
    assert [c.data_type for c in cells if c.value == text] == ["s"]
    assert sum(c.data_type == "f" for c in cells) == 4  # the progress totals


def test_a_slash_in_the_name_does_not_break_the_build(example, tmp_path):
    example["org"]["name"] = "Example Loaves/Fishes Pantry"
    for stem in ("file_stem", "onepager_stem", "packet_stem"):
        example.pop(stem, None)
    out, results = build(example, tmp_path, "build_workbook.py", "build_onepager.py", "build_print_packet.py")
    assert [r.returncode for r in results] == [0, 0, 0]
    assert os.path.basename(only(out, "*.xlsx")).startswith("Example Loaves Fishes Pantry")
