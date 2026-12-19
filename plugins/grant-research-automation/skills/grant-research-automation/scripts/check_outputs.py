#!/usr/bin/env python3
"""Check the built files before they go to the user.

Usage: python3 check_outputs.py OUTPUT_DIR [--forbid "Full Name" ...] [--sender "A local volunteer"]
Reports PDF page counts and metadata, workbook sheets and properties, and fails if any
--forbid string appears anywhere inside the files (text, metadata or compressed streams).
--sender also fails any file whose author fields name anyone other than the sign-off, so the
files stay anonymous even when the user's real name isn't known to the run.
In a workbook, it also fails any cell that shares its address with a link cell on another sheet:
phone viewers can draw that cell as a blue link, which makes it unreadable.
"""
import glob
import os
import re
import sys
import zipfile
import zlib

args = sys.argv[1:]
out_dir = args[0]
forbid = [args[i + 1] for i, a in enumerate(args) if a == "--forbid" and i + 1 < len(args)]
sender = next((args[i + 1] for i, a in enumerate(args) if a == "--sender" and i + 1 < len(args)), None)
OK_AUTHORS = {"", "openpyxl", "anonymous", "(anonymous)", "unspecified", "(unspecified)"}
bad = 0


def author_ok(value):
    v = (value or "").strip()
    return sender is None or v.lower() in OK_AUTHORS or v == sender

for path in sorted(glob.glob(os.path.join(out_dir, "*"))):
    name = os.path.basename(path)
    raw = open(path, "rb").read()
    texts = [raw.decode("latin1")]
    if path.endswith(".pdf"):
        for m in re.finditer(rb"stream\r?\n(.*?)endstream", raw, re.S):
            try:
                texts.append(zlib.decompress(m.group(1)).decode("latin1"))
            except Exception:
                pass
        pages = len(re.findall(rb"/Type\s*/Page[^s]", raw))
        author = re.search(rb"/Author\s*\((.*?)\)", raw)
        a = author.group(1).decode('latin1') if author else ""
        print(f"{name}: {pages} page(s); author = {a or '(none)'}")
        if not author_ok(a):
            print(f"  ERROR: PDF author is {a!r}, not the sign-off {sender!r}")
            bad += 1
    elif path.endswith(".xlsx"):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                texts.append(z.read(n).decode("utf-8", "ignore"))
            core = z.read("docProps/core.xml").decode("utf-8", "ignore")
            creator = re.search(r"<dc:creator[^>]*>(.*?)</dc:creator>", core)
            modby = re.search(r"<cp:lastModifiedBy[^>]*>(.*?)</cp:lastModifiedBy>", core)
            for label, m in (("creator", creator), ("last modified by", modby)):
                if m and not author_ok(m.group(1)):
                    print(f"  ERROR: workbook {label} is {m.group(1)!r}, not the sign-off {sender!r}")
                    bad += 1
            sheets = re.findall(r'<sheet [^>]*?name="(.*?)"', z.read("xl/workbook.xml").decode("utf-8", "ignore"))
        print(f"{name}: sheets = {sheets}; creator = {creator.group(1) if creator else '(none)'}")
        try:
            import openpyxl
            wb = openpyxl.load_workbook(path)
            links = {(ws.title, c.coordinate) for ws in wb.worksheets for row in ws.iter_rows() for c in row if c.hyperlink}
            for ws in wb.worksheets:
                for other, coord in sorted(links):
                    c = ws[coord]
                    if other != ws.title and c.value not in (None, "") and not c.hyperlink:
                        print(f"  ERROR: '{ws.title}'!{coord} ({str(c.value)[:30]!r}) shares its address with a link on "
                              f"'{other}'; phone viewers can show it as unreadable link text. Move the table or the links")
                        bad += 1
        except ImportError:
            print("  WARNING: openpyxl missing; link-overlap check skipped")
    else:
        print(f"{name}")
    blob = "\n".join(texts).lower()
    for f in forbid:
        if f and f.lower() in blob:
            print(f"  ERROR: {f!r} found inside {name}")
            bad += 1

print("OK" if not bad else f"{bad} problem(s)")
sys.exit(1 if bad else 0)
