"""validate_data.py is the last check before the files are built. These tests pin the rules the README promises."""
from conftest import EXAMPLE, run_script


def validate(write_json, data, *args):
    return run_script("validate_data.py", write_json("data.json", data), *args)


def test_example_data_passes():
    result = run_script("validate_data.py", EXAMPLE)
    assert result.returncode == 0, result.stdout
    assert "ERROR" not in result.stdout


def test_firm_date_needs_the_funders_own_quote(example, write_json):
    del example["prospects"][0]["next_quote"]
    result = validate(write_json, example)
    assert result.returncode == 1
    assert "has no next_quote" in result.stdout


def test_quote_must_contain_the_date(example, write_json):
    example["prospects"][0]["next_quote"] = '"Applications close June 9, 2027." (https://www.example.org/apply)'
    result = validate(write_json, example)
    assert result.returncode == 1
    assert "next_quote doesn't contain" in result.stdout


def test_wrong_weekday_is_caught(example, write_json):
    # March 1, 2027 is a Monday
    example["prospects"][0]["next"] = "Opens Mon, Feb 1, 2027; closes Tue, Mar 1, 2027 (one round a year)"
    result = validate(write_json, example)
    assert result.returncode == 1
    assert "wrong weekday" in result.stdout


def test_top_five_must_be_confirmed_at_the_source(example, write_json):
    example["prospects"][0]["sure"] = "From its IRS filing (2025), via Granted. Confirm by phone"
    result = validate(write_json, example)
    assert result.returncode == 1
    assert "top-5 prospect 1" in result.stdout


def test_audit_required_funder_is_blocked_when_org_has_no_audit(example, write_json):
    assert example["org"]["has_audit"] is False
    example["prospects"][1]["watch"] = "The foundation requires an audit from every applicant."
    result = validate(write_json, example)
    assert result.returncode == 1
    assert "requires an audit" in result.stdout


def test_audit_alternative_in_the_funders_words_is_allowed(example, write_json):
    example["prospects"][1]["watch"] = "Requires an audit or the most recent financial statement."
    result = validate(write_json, example)
    assert result.returncode == 0, result.stdout


def test_placeholder_text_is_blocked(example, write_json):
    example["prospects"][2]["how"] = "TBD"
    result = validate(write_json, example)
    assert result.returncode == 1
    assert "placeholder text" in result.stdout


def test_missing_link_is_blocked(example, write_json):
    example["prospects"][3]["link"] = ""
    result = validate(write_json, example)
    assert result.returncode == 1
    assert "empty 'link'" in result.stdout


def test_unknown_calendar_type_is_blocked(example, write_json):
    example["calendar"][0]["type"] = "Guess"
    result = validate(write_json, example)
    assert result.returncode == 1
    assert "date type" in result.stdout


def test_forbidden_name_is_blocked(example, write_json):
    example["kit_texts"][0]["text"] += " Prepared by Jordan Q. Sample."
    result = validate(write_json, example, "--forbid", "Jordan Q. Sample")
    assert result.returncode == 1
    assert "forbidden string" in result.stdout


def test_closing_date_needs_a_quote_too(example, write_json):
    example["prospects"][0]["next"] = "Opens Mon, Feb 1, 2027; closes Tue, Mar 23, 2027 (one round a year)"
    result = validate(write_json, example)
    assert result.returncode == 1 and "Mar 23, 2027" in result.stdout


def test_a_hedge_about_something_else_does_not_excuse_a_firm_date(example, write_json):
    example["prospects"][1].update(next="Fri, Apr 23, 2027; decisions usually take six weeks", next_quote="")
    result = validate(write_json, example)
    assert result.returncode == 1 and "has no next_quote" in result.stdout


def test_hedged_and_past_dates_need_no_quote(example, write_json):
    for text in ("2027 dates not published (2026: Apr 1 – Aug 1)", "Not published; last was Mar 5, 2026", "Rolling (any time)",
                 "Usually opens Mar 1", "Mon, Mar 1, 2027 (expected)", "Mon, Mar 1, 2027 (from older guidelines)"):
        example["prospects"][1].update(next=text, next_quote="")
        result = validate(write_json, example)
        assert result.returncode == 0, f"{text}: {result.stdout}"


def test_a_quote_may_give_the_date_in_numbers(example, write_json):
    example["prospects"][1].update(next="Fri, Apr 16, 2027", next_quote='"Due 4/16/2027." (https://www.example.org/riverbend)')
    assert validate(write_json, example).returncode == 0


def test_rows_with_missing_cells_are_named(example, write_json):
    del example["calendar"][0]["who"]
    example["partners"][0] = example["partners"][0][:2]
    result = validate(write_json, example)
    assert result.returncode == 1
    assert "calendar row 1" in result.stdout and "partners row 1" in result.stdout
