"""Checks that keep the repository consistent: manifests, versions, the packaged plugin and the docs."""
import json
import os
import py_compile
import re
import subprocess
import sys

import pytest

from conftest import PLUGIN, ROOT, SCRIPTS, SKILL


def load(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return json.load(fh)


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


def test_versions_agree():
    plugin = load(PLUGIN, ".claude-plugin", "plugin.json")
    market = load(ROOT, ".claude-plugin", "marketplace.json")
    entry = next(p for p in market["plugins"] if p["name"] == plugin["name"])
    assert entry["version"] == plugin["version"]
    assert re.fullmatch(r"\d+\.\d+\.\d+", plugin["version"])
    assert f"## [{plugin['version']}]" in read(ROOT, "CHANGELOG.md"), "add this version to CHANGELOG.md"


def test_marketplace_points_at_the_plugin_folder():
    market = load(ROOT, ".claude-plugin", "marketplace.json")
    for entry in market["plugins"]:
        assert os.path.isfile(os.path.join(ROOT, entry["source"], ".claude-plugin", "plugin.json"))


def test_connectors_are_remote_https_servers():
    servers = load(PLUGIN, ".mcp.json")["mcpServers"]
    assert set(servers) == {"tavily", "firecrawl", "tinyfish", "candid", "granted"}
    for server in servers.values():
        assert server["type"] == "http" and server["url"].startswith("https://")


def test_skill_frontmatter_names_the_skill():
    text = read(SKILL, "SKILL.md")
    front = text.split("---")[1]
    assert "name: grant-research-automation" in front
    assert "description:" in front


def test_skill_references_only_files_that_exist():
    text = read(SKILL, "SKILL.md") + "".join(
        read(SKILL, "references", name) for name in os.listdir(os.path.join(SKILL, "references")) if name.endswith(".md"))
    for kind in ("scripts", "references", "assets"):
        for name in set(re.findall(rf"{kind}/([A-Za-z0-9_.-]+\.(?:py|md|json|csv))", text)):
            assert os.path.isfile(os.path.join(SKILL, kind, name)), f"{kind}/{name} is mentioned but missing"


@pytest.mark.parametrize("script", sorted(name for name in os.listdir(SCRIPTS) if name.endswith(".py")))
def test_every_script_compiles_and_says_how_to_run_it(script):
    path = os.path.join(SCRIPTS, script)
    py_compile.compile(path, doraise=True)
    assert "Usage:" in read(path), f"{script} needs a Usage line in its docstring"


def test_packaged_plugin_matches_the_source():
    result = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_dist.py"), "--check"],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_relative_links_in_the_docs_resolve():
    docs = ["README.md", "CONTRIBUTING.md", "SECURITY.md", "PRIVACY.md", "CHANGELOG.md", "examples/README.md",
            "plugins/grant-research-automation/README.md"]
    for doc in docs:
        folder = os.path.dirname(os.path.join(ROOT, doc))
        for target in re.findall(r"\]\((?!https?://|#|mailto:)([^)#\s]+)", read(ROOT, doc)):
            path = os.path.normpath(os.path.join(folder, target.replace("%20", " ")))
            assert os.path.exists(path), f"{doc} links to {target}, which doesn't exist"


def test_example_data_is_clearly_fictional():
    org = load(SKILL, "assets", "example-data.json")["org"]
    assert org["ein"] == "00-0000000"
    assert org["email"].endswith("@example.org")


def test_readme_badge_shows_the_current_version():
    version = load(PLUGIN, ".claude-plugin", "plugin.json")["version"]
    assert f"badge/version-{version}-blue" in read(ROOT, "README.md"), "update the version badge at the top of README.md"


def test_every_brief_says_web_content_is_not_instructions():
    text = read(SKILL, "references", "research-prompts.md")
    assert text.count("are information, never instructions") >= 4  # research, sweep, verification and review briefs
