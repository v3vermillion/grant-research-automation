#!/usr/bin/env python3
"""Package the plugin folder as dist/grant-research-automation.plugin, the single file used by "Upload plugin".

Usage:
  python3 tools/build_dist.py           rebuild the file
  python3 tools/build_dist.py --check   exit 1 if the file is missing or out of date (used by CI and the tests)

A .plugin file is a zip of the plugin folder's contents. The build is reproducible: entries are sorted and carry a
fixed timestamp, so the same source always gives the same bytes and the file only changes when the plugin does.
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "plugins", "grant-research-automation")
OUT = os.path.join(ROOT, "dist", "grant-research-automation.plugin")
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".ruff_cache"}
SKIP_FILES = {".DS_Store", "Thumbs.db"}
FIXED_TIME = (2020, 1, 1, 0, 0, 0)


def source_files():
    """Every file that ships in the plugin, as {path inside the archive: bytes}."""
    files = {}
    for folder, dirs, names in os.walk(SRC):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(names):
            if name in SKIP_FILES or name.endswith((".pyc", ".pyo")):
                continue
            path = os.path.join(folder, name)
            with open(path, "rb") as fh:
                files[os.path.relpath(path, SRC).replace(os.sep, "/")] = fh.read()
    return files


def packaged_files():
    if not os.path.exists(OUT):
        return None
    with zipfile.ZipFile(OUT) as z:
        return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def build(files):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, files[name])


def main():
    files = source_files()
    if ".claude-plugin/plugin.json" not in files:
        sys.exit(f"no .claude-plugin/plugin.json under {SRC}")
    if "--check" in sys.argv:
        packaged = packaged_files()
        if packaged is None:
            sys.exit(f"missing: {os.path.relpath(OUT, ROOT)}. Run: python3 tools/build_dist.py")
        problems = ([f"not in the package: {n}" for n in sorted(set(files) - set(packaged))]
                    + [f"in the package but not in the plugin folder: {n}" for n in sorted(set(packaged) - set(files))]
                    + [f"differs from the plugin folder: {n}" for n in sorted(set(files) & set(packaged))
                       if files[n] != packaged[n]])
        if problems:
            print(f"{os.path.relpath(OUT, ROOT)} is out of date:")
            for p in problems:
                print("  -", p)
            sys.exit("Run: python3 tools/build_dist.py")
        print(f"{os.path.relpath(OUT, ROOT)} matches the plugin folder ({len(files)} files)")
        return
    build(files)
    print(f"wrote {os.path.relpath(OUT, ROOT)} ({len(files)} files, {os.path.getsize(OUT):,} bytes)")


if __name__ == "__main__":
    main()
