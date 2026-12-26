#!/usr/bin/env python3
"""Build the grant-opportunities workbook (.xlsx) from a data.json file.

Usage: python3 build_workbook.py data.json OUTPUT_DIR
Writes "<file_stem>.xlsx" into OUTPUT_DIR and prints its path.
See references/data-schema.md for the data.json format.
"""
import json
import os
import re
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.pagebreak import Break
from reportlab.pdfbase.pdfmetrics import stringWidth

D = json.load(open(sys.argv[1], encoding="utf-8"))
OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else "."
os.makedirs(OUT_DIR, exist_ok=True)

def safe_name(stem):
    """A file name every system accepts: letters, digits, spaces, dots, "_" and "-" (a "/" in a name once broke the build)."""
    return " ".join(re.sub(r"[^\w .\-]", " ", re.sub(r"['\u2019]", "", stem)).split()) or "Grant Opportunities"


ORG = D["org"]
NAME = ORG["name"]
SHORT = ORG.get("short") or NAME
YEAR = D["plan_year"]
P = D["prospects"]
N = len(P)
TOP = min(5, N)
SENDER = D.get("sender", "A local volunteer")
GIFT_FROM = (SENDER[0].lower() + SENDER[1:]) if SENDER.split(" ", 1)[0] in ("A", "An", "The") else SENDER  # "A volunteer" -> "a volunteer"; a name stays as written
TITLE = D.get("title") or f"{YEAR} Grant Opportunities for {NAME}"
STEM = safe_name(D.get("file_stem") or f"{NAME} {YEAR} Grant Opportunities")
ALLTAB = f"All {N} Prospects"
CALTAB = f"{YEAR} Calendar"

F = "Arial"
NAVY = "1F3A5F"
TEAL_LIGHT = "E8F0F7"
YELLOW = "FFF2B3"
GREY = "F3F3F3"
RED_LIGHT = "FBE3E1"
thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP_TOP = Alignment(wrap_text=True, vertical="top")
CENTER_TOP = Alignment(wrap_text=True, vertical="top", horizontal="center")
DATE_TYPES = {"Published": "E2EFDA", "Expected": "FFF2CC", "Suggested": "DDEBF7", "Rolling": GREY}


def font(size=11, bold=False, color="000000", italic=False, underline=None):
    return Font(name=F, size=size, bold=bold, color=color, italic=italic, underline=underline)


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = font(18, True, NAVY)
    ws.row_dimensions[1].height = 30
    if sub:
        ws["A2"] = sub
        ws["A2"].font = font(10, italic=True, color="595959")
    return 4 if sub else 3


def header_row(ws, r, headers, fill=NAVY):
    for c, h in enumerate(headers, 1):
        cell = ws.cell(r, c, h)
        cell.font = font(11, True, "FFFFFF")
        cell.fill = PatternFill("solid", fgColor=fill)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        cell.border = BORDER
    ws.row_dimensions[r].height = 32


def body_cell(ws, r, c, v, bold=False, fill=None, center=False, size=10):
    cell = ws.cell(r, c, v)
    cell.font = font(size, bold)
    cell.alignment = CENTER_TOP if center else WRAP_TOP
    cell.border = BORDER
    if fill:
        cell.fill = PatternFill("solid", fgColor=fill)
    return cell


def link_cell(ws, r, c, url, label="Open link"):
    cell = ws.cell(r, c, label if url else "")
    if url:
        cell.hyperlink = url
    cell.font = font(10, color="0563C1", underline="single")
    cell.alignment = WRAP_TOP
    cell.border = BORDER
    return cell


def widths(ws, ws_widths):
    for i, w in enumerate(ws_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def line_count(text, width, size=10):
    """How many lines a cell needs: words are wrapped the way Excel wraps them, using real Arial letter widths.

    Counting characters isn't enough: a long word moves to the next line whole, so a funder name could need three lines
    where a character count said two, and its last line was cut off. Text is measured in bold, the widest it can be.
    """
    room = (width * 7 - 2) * 0.75  # column width in characters -> points, less the cell's padding
    total = 0
    for part in str(text).split("\n"):
        lines, used = 1, 0.0
        for word in part.split(" "):
            w = stringWidth(word, "Helvetica-Bold", size)  # same letter widths as Arial Bold
            space = stringWidth(" ", "Helvetica-Bold", size) if used else 0
            if used and used + space + w > room:
                lines, used, space = lines + 1, 0.0, 0
            used += space + w
            while used > room:  # one word longer than the column (a web address) breaks across lines
                lines, used = lines + 1, used - room
        total += lines
    return total


def row_height(texts_widths, base=14, min_h=30, size=10):
    """Row height that shows every cell in full. Pass EVERY text column of the row, with its width."""
    lines = max([line_count(text, w, size) for text, w in texts_widths if text] or [1])
    return max(min_h, lines * base + 6)


def footer_text():
    return f"{SHORT} · {YEAR} Grant Opportunities · Page &P of &N".replace("&", "&&").replace("&&P", "&P").replace("&&N", "&N")


def print_setup(ws, landscape=True, repeat=None):
    ws.page_setup.orientation = "landscape" if landscape else "portrait"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5
    ws.print_options.horizontalCentered = True
    if repeat:
        ws.print_title_rows = repeat
    ws.oddFooter.center.text = footer_text()
    ws.oddFooter.center.size = 8


TOTALS = set()  # the cells that hold this script's own formulas
wb = Workbook()
wb.properties.creator = SENDER
wb.properties.lastModifiedBy = SENDER
wb.properties.title = TITLE

# ------------------------------------------------------------------ Start Here
ws = wb.active
ws.title = "Start Here"
ws.sheet_view.showGridLines = False
widths(ws, [3, 28, 90])
ws["B1"] = TITLE
ws["B1"].font = font(20, True, NAVY)
ws.row_dimensions[1].height = 34
ws["B2"] = D.get("subtitle") or f"A free gift from {GIFT_FROM} · Researched {D['prepared']} · No reply needed"
ws["B2"].font = font(11, italic=True, color="595959")
r = 4
urgent = D.get("urgent")
if urgent:
    ws.cell(r, 2, urgent.get("heading", "Do this first")).font = font(13, True, "C00000")
    r += 1
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
    c = ws.cell(r, 2, urgent["text"])
    c.font = font(11, True)
    c.alignment = WRAP_TOP
    c.fill = PatternFill("solid", fgColor=RED_LIGHT)
    ws.row_dimensions[r].height = row_height([(urgent["text"], 118)], base=15, min_h=40, size=11)
    r += 2

ws.cell(r, 2, "What this is").font = font(13, True, NAVY)
r += 1
ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
c = ws.cell(r, 2, D["what_this_is"])
c.font = font(11)
c.alignment = WRAP_TOP
ws.row_dimensions[r].height = row_height([(D["what_this_is"], 118)], base=15, min_h=40, size=11)

r += 2
ws.cell(r, 2, "The tabs").font = font(13, True, NAVY)
tabs = [
    ("Top 5", "The best opportunities, why each fits, and the first step for each."),
    (ALLTAB, "Every recommended funder with amounts, dates, how to apply and what to watch for. Yellow columns are for tracking your requests."),
    ("More Leads", "Partners to call or write (a conversation, not an application), small extras, and funders to watch for later."),
    (CALTAB, f"Every date in order, from now through December {YEAR}."),
    ("Application Kit", "The documents most funders ask for, plus ready-to-use text for applications and outreach."),
]
for name, desc in tabs:
    r += 1
    ws.cell(r, 2, name).font = font(11, True)
    ws.cell(r, 2).alignment = WRAP_TOP
    c = ws.cell(r, 3, desc)
    c.font = font(11)
    c.alignment = WRAP_TOP
    ws.row_dimensions[r].height = 32

r += 2
ws.cell(r, 2, "Good to know").font = font(13, True, NAVY)
notes = D.get("notes") or [
    "Dates marked \"Published\" come from the funder's own site. \"Expected\" dates follow last year's pattern or copies of IRS filings; confirm them before relying on them.",
    "Funders change their rules. Open each link to confirm details before applying.",
    "The \"Verified\" column shows where each funder's details were checked: on its own website, on its own IRS return, or only in a grant database's copy (confirm those before applying).",
    "Amounts come from each funder's guidelines or its recent grants to similar groups (public IRS filings and grant lists).",
    f"Yellow cells are for you to fill in. For example, in {ALLTAB}: Status \"Submitted\", Date submitted 1/8/{YEAR}, Amount requested $5,000.",
]
for n in notes:
    r += 1
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
    c = ws.cell(r, 2, "•  " + n)
    c.font = font(11)
    c.alignment = WRAP_TOP
    ws.row_dimensions[r].height = row_height([("•  " + n, 118)], base=15, min_h=20, size=11)
print_setup(ws, landscape=False)

# ------------------------------------------------------------------ Top 5
ws = wb.create_sheet("Top 5")
ws.sheet_view.showGridLines = False
r = title(ws, f"Top {TOP} Opportunities", f"Start with these. Full details are in the {ALLTAB} tab.")
hdr = ["#", "Funder", "Typical amount", "Next date", f"Why it fits {SHORT}", "First step", "Link"]
W = [4, 26, 24, 24, 40, 34, 11]
widths(ws, W)
header_row(ws, r, hdr)
for i, p in enumerate(P[:TOP], 1):
    rr = r + i
    vals = [i, p["name"], p["amount"], p["next"], p.get("why", ""), p.get("first", "")]
    for c, v in enumerate(vals, 1):
        body_cell(ws, rr, c, v, bold=(c == 2), center=(c == 1), size=11)
    link_cell(ws, rr, 7, p.get("link"))
    ws.row_dimensions[rr].height = row_height(list(zip(vals, W)), base=15, min_h=48, size=11)
ws.freeze_panes = ws.cell(r + 1, 1)
print_setup(ws, repeat=f"{r}:{r}")
TOP5_LAST_LINK_ROW = r + min(TOP, len(P))

# ------------------------------------------------------------------ All prospects
ws = wb.create_sheet(ALLTAB)
ws.sheet_view.showGridLines = False
ws["A1"] = f"All {N} Recommended Prospects"
ws["A1"].font = font(18, True, NAVY)
ws.row_dimensions[1].height = 30
ws["A2"] = "Ranked by fit, size, effort and timing. Yellow columns are for tracking your requests."
ws["A2"].font = font(10, italic=True, color="595959")
hdr = ["#", "Funder / program", "Type", "Typical amount", "Next date", "How to apply", "Effort",
       "Watch out for", "Similar groups funded", "Contact", "Verified", "Link",
       "Status", "Date submitted", "Amount requested", "Amount awarded", "Notes"]
W = [4, 24, 11, 20, 20, 30, 10, 38, 30, 26, 18, 10, 14, 12, 13, 13, 24]
widths(ws, W)
# Some phone viewers (iPhone previews) draw a link cell from one sheet onto other sheets at the same address,
# which turned this sheet's 'Effort' header into unreadable blue link text. Start the table below the Top 5
# links' rows, so those addresses stay empty here. check_outputs.py fails any workbook where they overlap.
HR = max(8, TOP5_LAST_LINK_ROW + 2)
for gap in range(7, HR):
    ws.row_dimensions[gap].height = 6
first, last = HR + 1, HR + N
ws["A4"] = "Your progress"
ws["A4"].font = font(12, True, NAVY)
summary = [
    ("Requests submitted", f"=COUNT(N{first}:N{last})", "0"),
    ("Grants awarded", f'=COUNTIF(M{first}:M{last},"Awarded")', "0"),
    ("Total requested", f"=SUM(O{first}:O{last})", '"$"#,##0'),
    ("Total awarded", f"=SUM(P{first}:P{last})", '"$"#,##0'),
]
for k, (lab, f, fmt) in enumerate(summary):
    col = 2 + k * 2
    ws.cell(5, col, lab).font = font(10, True, "595959")
    vc = ws.cell(6, col, f)
    TOTALS.add((ws.title, vc.coordinate))
    vc.font = font(14, True, NAVY)
    vc.number_format = fmt
    vc.alignment = Alignment(horizontal="left")
header_row(ws, HR, hdr)
for col in range(13, 18):
    ws.cell(HR, col).fill = PatternFill("solid", fgColor="8A6D00")
dv = DataValidation(type="list", formula1='"Not started,Researching,Submitted,Awarded,Declined,Skip"', allow_blank=True)
ws.add_data_validation(dv)
for i, p in enumerate(P, 1):
    rr = HR + i
    vals = [i, p["name"], p["type"], p["amount"], p["next"], p["how"], p["effort"],
            p["watch"], p["similar"], p["contact"], p["sure"]]
    fill = TEAL_LIGHT if i <= TOP else None
    for c, v in enumerate(vals, 1):
        body_cell(ws, rr, c, v, bold=(c == 2), fill=fill if c <= 2 else None, center=(c == 1))
    link_cell(ws, rr, 12, p.get("link"))
    dv.add(body_cell(ws, rr, 13, "Not started", fill=YELLOW))
    body_cell(ws, rr, 14, None, fill=YELLOW).number_format = "m/d/yyyy"
    for col in (15, 16):
        body_cell(ws, rr, col, None, fill=YELLOW).number_format = '"$"#,##0'
    body_cell(ws, rr, 17, None, fill=YELLOW)
    ws.row_dimensions[rr].height = row_height(list(zip(vals, W)))
ws.freeze_panes = ws.cell(HR + 1, 3)
ws.auto_filter.ref = f"A{HR}:Q{last}"
print_setup(ws, repeat=f"{HR}:{HR}")
ws.print_area = f"A1:L{last}"
ws.page_setup.paperSize = ws.PAPERSIZE_LEGAL

# ------------------------------------------------------------------ More Leads
ws = wb.create_sheet("More Leads")
ws.sheet_view.showGridLines = False
W = [34, 46, 46, 30]
widths(ws, W)
ws["A1"] = "More Leads"
ws["A1"].font = font(18, True, NAVY)
ws.row_dimensions[1].height = 30
r = 3


def section(ws, r, heading, note, hdr, rows):
    if not rows:
        return r
    ws.cell(r, 1, heading).font = font(13, True, NAVY)
    r += 1
    ws.cell(r, 1, note).font = font(10, italic=True, color="595959")
    r += 1
    header_row(ws, r, hdr)
    for row in rows:
        r += 1
        for c, v in enumerate(row, 1):
            body_cell(ws, r, c, v, bold=(c == 1))
        ws.row_dimensions[r].height = row_height(list(zip(row, W)))
    return r + 2


r = section(ws, r, "Partners to ask (no application)",
            f"A short call or email is the next step. The Why column says which of these already help {SHORT}.",
            ["Who", "What to ask", "Why", "Contact"], D.get("partners", []))
r = section(ws, r, "Small extras",
            "Smaller amounts, in-kind help, or a partner applies on the organization's behalf.",
            ["Program", "What", "When", "How"], D.get("extras", []))
r = section(ws, r, "Watch list", "Not a fit right now, but worth checking later.",
            ["Funder", "Why not now", "When to look again"], D.get("watch", []))
print_setup(ws)

# ------------------------------------------------------------------ Calendar
ws = wb.create_sheet(CALTAB)
ws.sheet_view.showGridLines = False
r = title(ws, f"{YEAR} Calendar", "Published = from the funder's site. Expected = based on last year or IRS filings; confirm first. Suggested = recommended timing.")
W = [20, 30, 56, 13, 9]
widths(ws, W)
header_row(ws, r, ["When", "Funder", "What to do", "Date type", "Done?"])
dv2 = DataValidation(type="list", formula1='"Yes,No"', allow_blank=True)
ws.add_data_validation(dv2)
for i, e in enumerate(D["calendar"], 1):
    rr = r + i
    body_cell(ws, rr, 1, e["when"], bold=True)
    body_cell(ws, rr, 2, e["who"])
    body_cell(ws, rr, 3, e["what"])
    body_cell(ws, rr, 4, e["type"], fill=DATE_TYPES.get(e["type"], GREY), center=True)
    dv2.add(body_cell(ws, rr, 5, None, fill=YELLOW, center=True))
    ws.row_dimensions[rr].height = row_height([(e["when"], 20), (e["who"], 30), (e["what"], 56)], min_h=20)
ws.freeze_panes = ws.cell(r + 1, 1)
print_setup(ws, landscape=False, repeat=f"{r}:{r}")

# ------------------------------------------------------------------ Application Kit
ws = wb.create_sheet("Application Kit")
ws.sheet_view.showGridLines = False
W = [40, 32, 50, 12]
widths(ws, W)
r = title(ws, "Application Kit", "Gather these once and reuse them for every application.")
ws.cell(r, 1, "1. Documents most funders ask for").font = font(13, True, NAVY)
r += 1
header_row(ws, r, ["Item", "Who asks", "Where to get it", "Have it?"])
dv3 = DataValidation(type="list", formula1='"Yes,No,In progress"', allow_blank=True)
ws.add_data_validation(dv3)
for item in D["checklist"]:
    r += 1
    for c, v in enumerate(item, 1):
        body_cell(ws, r, c, v, bold=(c == 1))
    dv3.add(body_cell(ws, r, 4, None, fill=YELLOW, center=True))
    ws.row_dimensions[r].height = row_height(list(zip(item, W)), min_h=22)

for k, blk in enumerate(D.get("kit_texts", []), 2):
    r += 2
    ws.cell(r, 1, f"{k}. {blk['heading']}").font = font(13, True, NAVY)
    if blk.get("note"):
        r += 1
        # Merged across the table and wrapped: left as one long line, a note ran past the last column, and
        # fit-to-page printing then shrank the whole tab to make room for it.
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(W))
        c = ws.cell(r, 1, blk["note"])
        c.font = font(10, italic=True, color="595959")
        c.alignment = WRAP_TOP
        ws.row_dimensions[r].height = row_height([(blk["note"], sum(W))], min_h=18)
    r += 1
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
    c = ws.cell(r, 1, blk["text"])
    c.font = font(11)
    c.alignment = WRAP_TOP
    c.fill = PatternFill("solid", fgColor=GREY)
    c.border = BORDER
    ws.row_dimensions[r].height = row_height([(blk["text"], sum(W))], base=14.5, size=11)
    if blk.get("page_break_after"):
        ws.row_breaks.append(Break(id=r + 1))
print_setup(ws, landscape=False)

# Text that starts with "=" (from a web page, say) must stay text. Only the four progress totals are real formulas.
for sheet in wb.worksheets:
    for row in sheet.iter_rows():
        for c in row:
            if c.data_type == "f" and (sheet.title, c.coordinate) not in TOTALS:
                c.data_type = "s"
                c.quotePrefix = True
out = os.path.join(OUT_DIR, STEM + ".xlsx")
wb.save(out)
print(out)
