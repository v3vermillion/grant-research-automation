#!/usr/bin/env python3
"""Build the one-page printable summary PDF from data.json.

Usage: python3 build_onepager.py data.json OUTPUT_DIR
Writes "<onepager_stem>.pdf" and prints its path. Text may use **bold** markers.
If the page overflows, the script trims calendar rows until it fits on one page. Exit 1 if it still doesn't fit.
"""
import json
import os
import re
import sys
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

D = json.load(open(sys.argv[1], encoding="utf-8"))
OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else "."
os.makedirs(OUT_DIR, exist_ok=True)
def safe_name(stem):
    """A file name every system accepts: letters, digits, spaces, dots, "_" and "-" (a "/" in a name once broke the build)."""
    return " ".join(re.sub(r"[^\w .\-]", " ", re.sub(r"['\u2019]", "", stem)).split()) or "Grant Opportunities"


ORG = D["org"]
NAME, SHORT, YEAR = ORG["name"], ORG.get("short") or ORG["name"], D["plan_year"]
SENDER = D.get("sender", "A local volunteer")
GIFT_FROM = (SENDER[0].lower() + SENDER[1:]) if SENDER.split(" ", 1)[0] in ("A", "An", "The") else SENDER  # "A volunteer" -> "a volunteer"; a name stays as written
TITLE = D.get("title") or f"{YEAR} Grant Opportunities for {NAME}"
WB_STEM = safe_name(D.get("file_stem") or f"{NAME} {YEAR} Grant Opportunities")
STEM = safe_name(D.get("onepager_stem") or f"{NAME} {YEAR} Grants One-Page Summary")
OP = D.get("onepager", {})
P = D["prospects"]
TOP = min(5, len(P))

NAVY = colors.HexColor("#1F3A5F")
RED_BG = colors.HexColor("#FBE3E1")
LIGHT = colors.HexColor("#E8F0F7")
GREY = colors.HexColor("#595959")
LINE = colors.HexColor("#BFBFBF")
S = {
    "title": ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=17, leading=20, textColor=NAVY),
    "sub": ParagraphStyle("s", fontName="Helvetica-Oblique", fontSize=8.5, leading=11, textColor=GREY),
    "h": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=3),
    "cell": ParagraphStyle("c", fontName="Helvetica", fontSize=8.5, leading=10.5),
    "cellb": ParagraphStyle("cb", fontName="Helvetica-Bold", fontSize=8.5, leading=10.5),
    "hdr": ParagraphStyle("hd", fontName="Helvetica-Bold", fontSize=8.5, leading=10.5, textColor=colors.white),
    "alert": ParagraphStyle("a", fontName="Helvetica", fontSize=9.5, leading=12.5),
    "foot": ParagraphStyle("f", fontName="Helvetica-Oblique", fontSize=7.5, leading=9.5, textColor=GREY),
}


def md(t):
    """Escape for ReportLab and turn **bold** into <b>bold</b>."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(str(t)))


class CheckBox(Flowable):
    def __init__(self, size=7):
        super().__init__()
        self.size = self.width = self.height = size

    def draw(self):
        self.canv.setLineWidth(0.6)
        self.canv.rect(0, 0, self.size, self.size)


def grid(rows, widths, zebra=False):
    t = Table(rows, colWidths=widths, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.4, LINE),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if zebra:
        st.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]))
    t.setStyle(TableStyle(st))
    return t


W = letter[0] - 1.2 * inch


def build(cal_limit):
    out = os.path.join(OUT_DIR, STEM + ".pdf")
    doc = SimpleDocTemplate(out, pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch,
                            topMargin=0.5 * inch, bottomMargin=0.45 * inch,
                            title=TITLE, author=SENDER, creator="", subject="")
    st = [Paragraph(md(TITLE), S["title"]),
          Paragraph(md(f"One-page summary · A free gift from {GIFT_FROM} · Researched {D['prepared']} · No reply needed. "
                       f"Full details are in the spreadsheet \"{WB_STEM}.\""), S["sub"]),
          Spacer(1, 8)]
    urgent = D.get("urgent")
    if urgent:
        t = Table([[Paragraph(md(urgent.get("pdf_text") or urgent["text"]), S["alert"])]], colWidths=[W])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), RED_BG), ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#C00000")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                               ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        st.append(t)

    st.append(Paragraph(f"Top {TOP} opportunities", S["h"]))
    rows = [[Paragraph(h, S["hdr"]) for h in ["#", "Funder", "Typical amount", "Next date", "First step"]]]
    for i, p in enumerate(P[:TOP], 1):
        rows.append([Paragraph(str(i), S["cell"]), Paragraph(md(p["name"]), S["cellb"]),
                     Paragraph(md(p.get("amount_short") or p["amount"]), S["cell"]),
                     Paragraph(md(p["next"]), S["cell"]), Paragraph(md(p.get("first", "")), S["cell"])])
    cw = [0.25 * inch, 1.75 * inch, 1.55 * inch, 1.6 * inch]
    cw.append(W - sum(cw))
    st.append(grid(rows, cw, zebra=True))
    if len(P) > TOP:
        st.append(Spacer(1, 2))
        st.append(Paragraph(md(f"{len(P) - TOP} more funders, with how to apply and what to watch for, are in the "
                               f"spreadsheet's All {len(P)} Prospects tab."), S["foot"]))

    gap = 8
    left_w = W * 0.58 - gap / 2
    right_w = W - left_w - gap
    cal = [e for e in D["calendar"] if e.get("near_term")][:cal_limit]
    cal_rows = [[Paragraph(h, S["hdr"]) for h in ["When", "What"]]]
    for e in cal:
        cal_rows.append([Paragraph(md(e["when"]), S["cellb"]), Paragraph(f"<b>{md(e['who'])}:</b> {md(e['what'])}", S["cell"])])
    ct = grid(cal_rows, [0.95 * inch, left_w - 0.95 * inch])

    ready = OP.get("ready") or [c[0] for c in D["checklist"][:8]]
    rt_rows = [[Paragraph("Get ready once, reuse everywhere", S["hdr"]), ""]]
    rt_rows += [[CheckBox(), Paragraph(md(x), S["cell"])] for x in ready]
    rt = Table(rt_rows, colWidths=[0.22 * inch, right_w - 0.22 * inch])
    rt.setStyle(TableStyle([("SPAN", (0, 0), (1, 0)), ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                            ("BOX", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
    right_parts = [[rt]]
    lines = OP.get("partner_lines") or [f"**{p[0]}:** {p[1]}" for p in D.get("partners", [])[:4]]
    if lines:
        pt_rows = [[Paragraph("Worth a call or email (no application)", S["hdr"])]]
        pt_rows += [[Paragraph(md(x), S["cell"])] for x in lines]
        pt = Table(pt_rows, colWidths=[right_w])
        pt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("BOX", (0, 0), (-1, -1), 0.4, LINE),
                                ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
        right_parts += [[Spacer(1, 6)], [pt]]
    right = Table(right_parts, colWidths=[right_w])
    right.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    st.append(Paragraph("The next two months, and getting ready", S["h"]))
    side = Table([[ct, right]], colWidths=[left_w + gap, right_w])
    side.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                              ("RIGHTPADDING", (0, 0), (0, 0), gap), ("RIGHTPADDING", (1, 0), (1, 0), 0),
                              ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    st.append(side)
    st.append(Spacer(1, 8))
    st.append(Paragraph(md(
        f"Everything here comes from public sources (funder websites and IRS filings) checked in {D['prepared']}. Funders change "
        f"their rules, so confirm details on each funder's site before applying. Nobody has contacted any funder on {NAME}'s behalf."),
        S["foot"]))
    pages = []
    doc.build(st, onLaterPages=lambda c, d: pages.append(1))
    return out, 1 + len(pages)


limit = OP.get("calendar_rows", 11)
while True:
    path, n_pages = build(limit)
    if n_pages == 1 or limit <= 4:
        break
    limit -= 1
print(path, f"(pages: {n_pages}, calendar rows: {limit})")
if n_pages != 1:
    sys.exit("ERROR: the summary runs onto a second page even with the shortest calendar. Shorten the longest texts in "
             "data.json (urgent.pdf_text, the top 5's first steps, onepager.ready, onepager.partner_lines) and build again.")
