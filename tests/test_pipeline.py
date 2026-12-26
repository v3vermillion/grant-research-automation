"""The scripts between research and build: grading, merging, the funder sweep, link listing and the gate."""
import json

from conftest import EXAMPLE, run_script

OFFICIAL = "https://www.example.org/grants"
DATABASE = "https://www.instrumentl.com/foundations/example"


def prospect(funder, **over):
    base = {"funder": funder, "program": "", "ein": "", "type": "Foundation", "amount_range": "$1,000-$5,000",
            "next_deadline": "Rolling", "date_status": "Rolling", "sources": [OFFICIAL],
            "eligibility_quotes": ['"Open to 501(c)(3) organizations in the county." (https://www.example.org/grants)'],
            "faith_rule": "none found", "effort": "Low", "confidence": "Likely"}
    return {**base, **over}


def fragment(**over):
    base = {"fragment": "3-4 Community foundations",
            "prospects": [prospect("Alpha Fund"), prospect("Beta Trust"), prospect("Gamma Foundation")],
            "partners": [],
            "rejected": [{"funder": f"Rejected {i}", "program": "", "reason": "outside the stated area"} for i in range(3)],
            "peer_grants": [], "fact_corrections": [],
            "search_log": ["PLAN: community foundations"] + [f"query {i} -> result" for i in range(15)]}
    return {**base, **over}


def test_grade_passes_a_well_sourced_fragment(tmp_path, write_json):
    write_json("research/3-4.json", fragment())
    result = run_script("grade_fragment.py", tmp_path)
    assert result.returncode == 0, result.stdout
    assert json.loads((tmp_path / "grades.json").read_text())["3-4"]["pass"] is True


def test_grade_fails_thin_research(tmp_path, write_json):
    thin = fragment(prospects=[prospect("Alpha Fund", sources=[DATABASE])], rejected=[], search_log=["one query -> nothing"])
    write_json("research/3-4.json", thin)
    result = run_script("grade_fragment.py", tmp_path)
    assert result.returncode == 1
    problems = " ".join(json.loads((tmp_path / "grades.json").read_text())["3-4"]["problems"])
    assert "distinct searches" in problems
    assert "official" in problems
    assert "rejected" in problems


def test_grade_accepts_a_saturated_search_log(tmp_path, write_json):
    log = [f"query {i} -> result" for i in range(12)] + ["SATURATED: eight searches in a row found nothing new"]
    write_json("research/3-4.json", fragment(search_log=log))
    assert run_script("grade_fragment.py", tmp_path).returncode == 0


def test_merge_keeps_a_funders_programs_apart_and_flags_conflicts(tmp_path, write_json):
    write_json("research/3-4.json", fragment(prospects=[
        prospect("River Bank", program="Sponsorships"),
        prospect("River Bank", program="Invitation Grants"),
        prospect("Alpha Fund", next_deadline="Mar 1, 2027")]))
    write_json("research/3-5.json", fragment(
        prospects=[prospect("Alpha Fund", next_deadline="Apr 1, 2027")],
        rejected=[{"funder": "Alpha Fund", "program": "", "reason": "preselected only"}]))
    write_json("research/2-B.json", {"prospects": [], "rejected": [], "search_log": [],
                                     "existing_funders": [{"funder": "Beta Trust", "year": 2025, "amount": "$2,000"}]})
    write_json("research/3-1.json", fragment(prospects=[prospect("Beta Trust")]))
    result = run_script("merge_research.py", tmp_path)
    assert result.returncode == 0, result.stderr
    merged = json.loads((tmp_path / "merged.json").read_text())
    names = [c["funder"] for c in merged["candidates"]]
    assert "River Bank – Sponsorships" in names and "River Bank – Invitation Grants" in names
    issues = json.dumps(merged["conflicts"])
    assert "next_deadline" in issues                    # two fragments gave different dates
    assert "preselected only" in issues                 # kept by one fragment, rejected by another
    assert "already funds the organization" in issues   # an existing funder must not become a new prospect
    assert (tmp_path / "candidates.md").read_text().startswith("# Candidates")


def test_sweep_list_reads_city_pages_and_drops_non_grantmakers(tmp_path, write_json):
    page = "\n".join([
        "# Foundations in Example City, ST",
        "| Foundation | Total giving | City |",
        "| [Smith Family Foundation](https://www.example.org/a) | $250,000 | Example City |",
        "| [Example University](https://www.example.org/b) | $900,000 | Example City |",
        "| [Tiny Fund](https://www.example.org/c) | $5,000 | Example City |"])
    saved = write_json("page.json", {"results": [{
        "url": "https://www.instrumentl.com/foundations/st/example-city/human-services",
        "title": "Foundations in Example City, ST", "raw_content": page}]})
    result = run_script("sweep_list.py", tmp_path / "sweep", saved)
    assert result.returncode == 0, result.stderr
    kept = (tmp_path / "sweep" / "funders.tsv").read_text()
    assert "Smith Family Foundation" in kept
    assert "Example University" not in kept and "Tiny Fund" not in kept


def test_sweep_screen_scores_cause_fit_and_closed_doors(tmp_path):
    sweep = tmp_path / "sweep"
    sweep.mkdir()
    (sweep / "open.md").write_text("## Mission\nBasic needs for families.\n## Application Info\nSend a letter.\n"
                                   "## Recent Grants\n- Example Food Pantry — $5K\n", encoding="utf-8")
    (sweep / "closed.md").write_text("Contributes only to preselected organizations.\n## Recent Grants\n"
                                     "- Example Food Pantry — $5K\n", encoding="utf-8")
    (sweep / "manifest-S1.tsv").write_text(
        "name\tein\tcandid_accepts\tgranted_file\n"
        f"Open Door Foundation\t111111111\ttrue\t{sweep / 'open.md'}\n"
        f"Closed Door Foundation\t222222222\tunknown\t{sweep / 'closed.md'}\n", encoding="utf-8")
    result = run_script("sweep_screen.py", sweep, "--keywords", "food,pantry")
    assert result.returncode == 0, result.stderr
    rows = {r["name"]: r for r in json.loads((sweep / "screened.json").read_text())}
    assert rows["Open Door Foundation"]["survivor"] is True
    assert rows["Closed Door Foundation"]["survivor"] is False


def test_list_links_marks_pages_a_verifier_already_opened(tmp_path, write_json):
    with open(EXAMPLE, encoding="utf-8") as fh:
        data = json.load(fh)
    first = data["prospects"][0]
    write_json("data.json", data)
    write_json("verify/V1.json", {"claims": [{"funder": first["name"], "claim": "deadline", "status": "CONFIRMED",
                                             "quote": "applications open February 1, 2027", "url": first["link"]}]})
    result = run_script("list_links.py", tmp_path / "data.json")
    assert result.returncode == 0, result.stderr
    status = {line.split("\t")[1]: line.split("\t")[2] for line in result.stdout.splitlines()}
    assert status[first["link"]] == "opened in Step 5"
    assert status[data["prospects"][1]["link"]] == "check"


def test_gate_stays_closed_until_every_step_left_its_output(tmp_path, write_json):
    result = run_script("gate.py", tmp_path)
    assert result.returncode == 1
    assert "GATE CLOSED" in result.stdout

    filler = "x" * 60
    (tmp_path / "status.md").write_text(f"Tools: Tavily ok · IRS e-file ok\n{filler}\n", encoding="utf-8")
    for name in ("intake.md", "factsheet.md", "irs.md", "candidates.md", "shortlist.md", "sweep/screened.md"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(filler, encoding="utf-8")
    for i in range(1, 6):
        write_json(f"research/3-{i}.json", fragment())
    for i in range(1, 4):
        write_json(f"verify/V{i}.json", {"claims": []})
    write_json("grades.json", {f"3-{i}": {"pass": True} for i in range(1, 6)})
    write_json("review.json", {"mismatches": [], "links": [], "skeptic": [], "concerns": [], "not_checked": []})

    result = run_script("gate.py", tmp_path)           # everything but data.json
    assert result.returncode == 1 and "data.json" in result.stdout

    with open(EXAMPLE, encoding="utf-8") as fh:
        write_json("data.json", json.load(fh))
    result = run_script("gate.py", tmp_path)
    assert result.returncode == 0, result.stdout
    assert "GATE OPEN" in result.stdout

    write_json("grades.json", {"3-1": {"pass": False}})  # a failed fragment with no rerun recorded
    result = run_script("gate.py", tmp_path)
    assert result.returncode == 1 and "no rerun recorded" in result.stdout


def city_page(*names):
    rows = [f"| [{n}](https://www.example.org/a) | $250,000 | Example City |" for n in names]
    return {"results": [{"url": "https://www.instrumentl.com/foundations/st/example-city/human-services",
                         "title": "Foundations in Example City, ST",
                         "raw_content": "\n".join(["# Foundations in Example City, ST", *rows])}]}


def test_sweep_list_reads_a_saved_result_with_text_after_the_json(tmp_path):
    saved = tmp_path / "saved.txt"
    saved.write_text(json.dumps(city_page("Smith Family Foundation")) + "\nExtracted 1 page {ok}.", encoding="utf-8")
    result = run_script("sweep_list.py", tmp_path / "sweep", saved)
    assert result.returncode == 0, result.stderr
    assert "Smith Family Foundation" in (tmp_path / "sweep" / "funders.tsv").read_text()


def test_sweep_list_names_a_bad_file_and_reads_the_rest(tmp_path, write_json):
    broken = tmp_path / "broken.txt"
    broken.write_text('{"results": [{"url": "cut o', encoding="utf-8")
    good = write_json("good.json", city_page("Smith Family Foundation"))
    result = run_script("sweep_list.py", tmp_path / "sweep", broken, good)
    assert result.returncode == 0, result.stderr
    assert "WARNING" in result.stdout and "broken.txt" in result.stdout
    assert "Smith Family Foundation" in (tmp_path / "sweep" / "funders.tsv").read_text()


def test_sweep_list_fails_when_nothing_was_read(tmp_path):
    empty = tmp_path / "empty.txt"
    empty.write_text("", encoding="utf-8")
    assert run_script("sweep_list.py", tmp_path / "sweep", empty).returncode == 1


def test_apify_budget_stops_an_agent_at_its_limit(tmp_path):
    assert run_script("apify_budget.py", tmp_path, "3-1", "8").stdout.startswith("OK")
    refused = run_script("apify_budget.py", tmp_path, "3-1", "1")
    assert refused.returncode == 1 and refused.stdout.startswith("STOP")
    assert run_script("apify_budget.py", tmp_path, "3-2", "1").returncode == 0


def test_apify_budget_stops_everyone_at_the_run_limit(tmp_path):
    granted = sum(8 for i in range(20) if run_script("apify_budget.py", tmp_path, f"agent-{i}", "8").returncode == 0)
    assert granted <= 130


def test_apify_budget_closes_on_real_spending(tmp_path):
    run_script("apify_budget.py", tmp_path, "--usage", "1.00")  # other chats on the account had already spent this
    assert "Open" in run_script("apify_budget.py", tmp_path, "--usage", "1.30").stdout
    assert "CLOSED" in run_script("apify_budget.py", tmp_path, "--usage", "1.46").stdout
    assert run_script("apify_budget.py", tmp_path, "V1", "1").returncode == 1


def test_merge_keeps_same_name_funders_with_different_eins_apart(tmp_path, write_json):
    write_json("research/3-1.json", fragment(prospects=[prospect("Example Family Foundation", ein="11-1111111")]))
    write_json("research/3-4.json", fragment(prospects=[prospect("Example Charitable Trust", ein="22-2222222")]))
    assert run_script("merge_research.py", tmp_path).returncode == 0
    merged = json.loads((tmp_path / "merged.json").read_text())
    assert len(merged["candidates"]) == 2
    assert any(c.get("field") == "ein" for c in merged["conflicts"])


def test_merge_still_joins_one_funder_found_twice(tmp_path, write_json):
    write_json("research/3-1.json", fragment(prospects=[prospect("Example Family Foundation", ein="11-1111111")]))
    write_json("research/3-4.json", fragment(prospects=[prospect("The Example Family Foundation, Inc.")]))
    assert run_script("merge_research.py", tmp_path).returncode == 0
    merged = json.loads((tmp_path / "merged.json").read_text())
    assert [c["found_in"] for c in merged["candidates"]] == [["3-1", "3-4"]]
    assert merged["conflicts"] == []


def test_merge_survives_plain_text_and_null_lists(tmp_path, write_json):
    write_json("research/3-1.json", {"prospects": None, "partners": ["Example Rotary Club"], "rejected": ["Example Fund: too far"]})
    result = run_script("merge_research.py", tmp_path)
    assert result.returncode == 0, result.stderr
    assert "WARNING" in result.stdout
    assert json.loads((tmp_path / "merged.json").read_text())["partners"][0]["who"] == "Example Rotary Club"
