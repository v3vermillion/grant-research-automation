#!/usr/bin/env python3
"""Rebuild the sample output in examples/ from the plugin's fictional example data.

Usage: python3 tools/build_examples.py [OUTPUT_DIR]     (default: examples/)

Runs the same validator, builders and output check a real run uses, in the same order, so the files in examples/
are exactly what the plugin produces. Needs openpyxl and reportlab (see requirements-dev.txt).
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "plugins", "grant-research-automation", "skills", "grant-research-automation")
DATA = os.path.join(SKILL, "assets", "example-data.json")
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "examples")


def run(script, *args):
    cmd = [sys.executable, os.path.join(SKILL, "scripts", script), *args]
    print("$", script, *[os.path.relpath(a, ROOT) if os.path.isabs(a) else a for a in args])
    subprocess.run(cmd, check=True)


run("validate_data.py", DATA)
for builder in ("build_workbook.py", "build_onepager.py", "build_print_packet.py"):
    run(builder, DATA, OUT)
run("check_outputs.py", OUT, "--sender", "A local volunteer")
