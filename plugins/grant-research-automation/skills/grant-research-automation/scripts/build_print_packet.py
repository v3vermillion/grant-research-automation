#!/usr/bin/env python3
"""Build a print-ready packet (letter size, portrait) from data.json.

For hand delivery when the organization may not have seen the email: every web address
is written out in full, wording is for paper, and ready-to-use text is large enough to retype.
Usage: python3 build_print_packet.py data.json OUTPUT_DIR
Optional data.json field "print_note": a line for the cover, e.g. that the same files were
emailed to the organization on a given date.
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
from reportlab.platypus import (Flowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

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
STEM = safe_name(D.get("packet_stem") or f"{NAME} {YEAR} Grants Print Packet")
P = D["prospects"]
TOP = min(5, len(P))

NAVY = colors.HexColor("#1F3A5F")
RED_BG = colors.HexColor("#FBE3E1")
LIGHT = colors.HexColor("#E8F0F7")
GREY_BG = colors.HexColor("#F3F3F3")
GREY = colors.HexColor("#595959")
LINE = colors.HexColor("#BFBFBF")
S = {
    "title": ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=NAVY),
    "sub": ParagraphStyle("s", fontName="Helvetica-Oblique", fontSize=10, leading=13, textColor=GREY),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=15, leading=19, textColor=NAVY, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=NAVY, spaceBefore=8, spaceAfter=4),
    "body": ParagraphStyle("b", fontName="Helvetica", fontSize=10.5, leading=14),
    "cell": ParagraphStyle("c", fontName="Helvetica", fontSize=9.5, leading=12),
    "cellb": ParagraphStyle("cb", fontName="Helvetica-Bold", fontSize=9.5, leading=12),
    "hdr": ParagraphStyle("hd", fontName="Helvetica-Bold", fontSize=9.5, leading=12, textColor=colors.white),
    "copy": ParagraphStyle("cp", fontName="Helvetica", fontSize=11.5, leading=15.5),
    "note": ParagraphStyle("n", fontName="Helvetica-Oblique", fontSize=9, leading=12, textColor=GREY),
}
W = letter[0] - 1.3 * inch


def md(t):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(str(t))).replace("\n", "<br/>")


class CheckBox(Flowable):
    def __init__(self, size=8):
        super().__init__()
        self.size = self.width = self.height = size

    def draw(self):
        self.canv.setLineWidth(0.7)
        self.canv.rect(0, 0, self.size, self.size)


def grid(rows, widths, zebra=True):
    t = Table(rows, colWidths=widths, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.4, LINE),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if zebra:
        st.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]))
    t.setStyle(TableStyle(st))
    return t


def boxed(text, style, bg, border=None):
    t = Table([[Paragraph(text, style)]], colWidths=[W])
    st = [("BACKGROUND", (0, 0), (-1, -1), bg), ("LEFTPADDING", (0, 0), (-1, -1), 9),
          ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]
    if border:
        st.append(("BOX", (0, 0), (-1, -1), 0.8, border))
    t.setStyle(TableStyle(st))
    return t


def footer(c, d):
    c.saveState()
    c.setFont("Helvetica", 8)
    c.setFillColor(GREY)
    c.drawCentredString(letter[0] / 2, 0.4 * inch, f"{SHORT} · {YEAR} Grant Opportunities · Page {d.page}")
    c.restoreState()


st = []
# ---- cover
st += [Paragraph(md(TITLE), S["title"]),
       Paragraph(md(f"Printed packet · A free gift from {GIFT_FROM} · Researched {D['prepared']} · No reply needed"), S["sub"]),
       Spacer(1, 10)]
if D.get("print_note"):
    st += [boxed(md(D["print_note"]), S["body"], LIGHT), Spacer(1, 8)]
if D.get("urgent"):
    st += [boxed(md(D["urgent"].get("pdf_text") or D["urgent"]["text"]), S["body"], RED_BG, colors.HexColor("#C00000")), Spacer(1, 8)]
st += [Paragraph("What this is", S["h2"]), Paragraph(md(D["what_this_is"]), S["body"]),
       Paragraph("What's inside", S["h2"])]
for line in [f"Top {TOP} opportunities and the first step for each", f"All {len(P)} recommended funders, with full web addresses",
             f"{YEAR} calendar of dates", "Application kit: documents to gather and ready-to-use text",
             "More leads: partners to call, small extras, and funders to watch"]:
    st.append(Paragraph("•  " + md(line), S["body"]))
st.append(Spacer(1, 8))
st.append(Paragraph(md("Dates marked Published come from the funder's own site. Expected dates follow last year's pattern or IRS "
                       "filings; confirm them first. Funders change their rules, so check each web address before applying. "
                       f"Nobody has contacted any funder on {NAME}'s behalf."), S["note"]))
st.append(PageBreak())

# ---- top 5
st.append(Paragraph(f"Top {TOP} opportunities", S["h1"]))
for i, p in enumerate(P[:TOP], 1):
    rows = [[Paragraph(f"{i}. {md(p['name'])}", S["hdr"]), ""],
            [Paragraph("Typical amount", S["cellb"]), Paragraph(md(p["amount"]), S["cell"])],
            [Paragraph("Next date", S["cellb"]), Paragraph(md(p["next"]), S["cell"])],
            [Paragraph("Why it fits", S["cellb"]), Paragraph(md(p.get("why", "")), S["cell"])],
            [Paragraph("First step", S["cellb"]), Paragraph(md(p.get("first", "")), S["cell"])],
            [Paragraph("Web address", S["cellb"]), Paragraph(md(p.get("link", "")), S["cell"])]]
    t = Table(rows, colWidths=[1.25 * inch, W - 1.25 * inch])
    t.setStyle(TableStyle([("SPAN", (0, 0), (1, 0)), ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                           ("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    st += [KeepTogether([t]), Spacer(1, 8)]
st.append(PageBreak())

# ---- all prospects
st.append(Paragraph(f"All {len(P)} recommended funders", S["h1"]))
for i, p in enumerate(P, 1):
    fields = [("Type", p["type"]), ("Typical amount", p["amount"]), ("Next date", p["next"]), ("How to apply", p["how"]),
              ("Effort", p["effort"]), ("Watch out for", p["watch"]), ("Similar groups funded", p["similar"]),
              ("Contact", p["contact"]), ("Verified", p["sure"]), ("Web address", p.get("link", ""))]
    rows = [[Paragraph(f"{i}. {md(p['name'])}", S["hdr"]), ""]]
    rows += [[Paragraph(k, S["cellb"]), Paragraph(md(v), S["cell"])] for k, v in fields if v]
    rows.append([Paragraph("Status / notes", S["cellb"]), Paragraph("", S["cell"])])
    t = Table(rows, colWidths=[1.45 * inch, W - 1.45 * inch])
    t.setStyle(TableStyle([("SPAN", (0, 0), (1, 0)), ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                           ("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, -1), (-1, -1), 16)]))
    st += [KeepTogether([t]), Spacer(1, 9)]
st.append(PageBreak())

# ---- calendar
st.append(Paragraph(f"{YEAR} calendar", S["h1"]))
rows = [[Paragraph(h, S["hdr"]) for h in ["Done", "When", "Funder", "What to do", "Date type"]]]
for e in D["calendar"]:
    rows.append([CheckBox(), Paragraph(md(e["when"]), S["cellb"]), Paragraph(md(e["who"]), S["cell"]),
                 Paragraph(md(e["what"]), S["cell"]), Paragraph(md(e["type"]), S["cell"])])
st += [grid(rows, [0.45 * inch, 1.2 * inch, 1.75 * inch, W - 4.35 * inch, 0.95 * inch]), PageBreak()]

# ---- application kit
st.append(Paragraph("Application kit", S["h1"]))
st.append(Paragraph("Documents most funders ask for", S["h2"]))
rows = [[Paragraph(h, S["hdr"]) for h in ["Have it", "Item", "Who asks", "Where to get it"]]]
for item in D["checklist"]:
    rows.append([CheckBox(), Paragraph(md(item[0]), S["cellb"]), Paragraph(md(item[1]), S["cell"]), Paragraph(md(item[2]), S["cell"])])
st.append(grid(rows, [0.55 * inch, 2.0 * inch, 1.9 * inch, W - 4.45 * inch]))
for blk in D.get("kit_texts", []):
    parts = [Paragraph(md(blk["heading"]), S["h2"])]
    if blk.get("note"):
        parts.append(Paragraph(md(blk["note"]), S["note"]))
    parts.append(boxed(md(blk["text"]), S["copy"], GREY_BG))
    st += [Spacer(1, 6), KeepTogether(parts)]
st.append(PageBreak())

# ---- more leads
st.append(Paragraph("More leads", S["h1"]))
for heading, hdr, rows_src, cw in [
    ("Partners to ask (no application)", ["Who", "What to ask", "Why", "Contact"], D.get("partners", []), [1.6, 2.0, 2.0, None]),
    ("Small extras", ["Program", "What", "When", "How"], D.get("extras", []), [1.6, 1.5, 1.3, None]),
    ("Watch list", ["Funder", "Why not now", "When to look again"], D.get("watch", []), [1.9, 2.8, None]),
]:
    if not rows_src:
        continue
    widths = [w * inch for w in cw[:-1]]
    widths.append(W - sum(widths))
    rows = [[Paragraph(h, S["hdr"]) for h in hdr]]
    rows += [[Paragraph(md(v), S["cellb"] if k == 0 else S["cell"]) for k, v in enumerate(r)] for r in rows_src]
    st += [Paragraph(heading, S["h2"]), grid(rows, widths), Spacer(1, 6)]

out = os.path.join(OUT_DIR, STEM + ".pdf")
doc = SimpleDocTemplate(out, pagesize=letter, leftMargin=0.65 * inch, rightMargin=0.65 * inch,
                        topMargin=0.6 * inch, bottomMargin=0.65 * inch, title=TITLE, author=SENDER, creator="", subject="")
doc.build(st, onFirstPage=footer, onLaterPages=footer)
print(out)
