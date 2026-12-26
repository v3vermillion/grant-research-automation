#!/usr/bin/env python3
"""Check the built files before they go to the user.

Usage: python3 check_outputs.py OUTPUT_DIR [--forbid "Full Name" ...] [--sender "A local volunteer"]
Reports PDF page counts and metadata, workbook sheets and properties, and fails if any
--forbid string appears anywhere inside the files: their names, metadata, and the text on every page and sheet.
It also fails when the folder is missing or holds no workbook or PDF (a wrong path must not look like a pass), and
when the one-page summary isn't exactly one page.
--sender also fails any file whose author fields name anyone other than the sign-off, so the
files stay anonymous even when the user's real name isn't known to the run.
In a workbook, it also fails any cell that shares its address with a link cell on another sheet:
phone viewers can draw that cell as a blue link, which makes it unreadable.
"""
import base64
import glob
import html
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


def pdf_page_text(raw):
    """The words printed on a PDF's pages. ReportLab compresses each page and then writes it as ASCII85 text."""
    words = []
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", raw, re.S):
        data = m.group(1).strip()
        try:
            if data.endswith(b"~>"):
                data = base64.a85decode(data[:-2])
            page = zlib.decompress(data).decode("latin1")
        except (ValueError, zlib.error):
            continue
        for s in re.findall(r"\(((?:\\.|[^\\()])*)\)", page, re.S):
            s = re.sub(r"\\([0-7]{1,3})", lambda o: chr(int(o.group(1), 8)), s)
            words.append(re.sub(r"\\(.)", r"\1", s))
    return " ".join(words)


def contains(text, name):
    """True if the name appears, whatever the case, and even when a line break falls inside it."""
    parts = [re.escape(w) for w in name.lower().split()]
    return bool(parts) and re.search(r"(?<!\w)" + r"\s+".join(parts) + r"(?!\w)", re.sub(r"\s+", " ", text.lower())) is not None


def author_ok(value):
    v = (value or "").strip()
    return sender is None or v.lower() in OK_AUTHORS or v == sender

paths = sorted(glob.glob(os.path.join(out_dir, "*")))
if not any(p.endswith((".xlsx", ".pdf")) for p in paths):
    print(f"ERROR: no workbook or PDF in {out_dir!r}. Check the path, or build the files first.")
    sys.exit(1)
for path in paths:
    if os.path.isdir(path):
        continue
    name = os.path.basename(path)
    raw = open(path, "rb").read()
    texts = [raw.decode("latin1")]
    if path.endswith(".pdf"):
        texts.append(pdf_page_text(raw))
        pages = len(re.findall(rb"/Type\s*/Page[^s]", raw))
        author = re.search(rb"/Author\s*\((.*?)\)", raw)
        a = author.group(1).decode('latin1') if author else ""
        print(f"{name}: {pages} page(s); author = {a or '(none)'}")
        if re.search(r"one[- ]page", name, re.I) and pages != 1:
            print(f"  ERROR: the one-page summary has {pages} pages. Shorten its texts and rebuild (see build_onepager.py's message)")
            bad += 1
        if not author_ok(a):
            print(f"  ERROR: PDF author is {a!r}, not the sign-off {sender!r}")
            bad += 1
    elif path.endswith(".xlsx"):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                texts.append(html.unescape(z.read(n).decode("utf-8", "ignore")))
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
    for f in forbid:
        if f and any(contains(t, f) or f.lower() in t.lower() for t in [name, *texts]):
            print(f"  ERROR: {f!r} found inside {name}")
            bad += 1

print("OK" if not bad else f"{bad} problem(s)")
sys.exit(1 if bad else 0)
