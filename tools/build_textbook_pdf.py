#!/usr/bin/env python3
"""Render the Markdown textbook into a single, bookmarked PDF.

Usage:
    python3 tools/build_textbook_pdf.py [--out PATH]
    python3 tools/build_textbook_pdf.py --pages pages.json --out out.pdf

Two passes are used: the first records the page number of every chapter and
section heading, the second rebuilds with a two-level table of contents and
"Page N of M" footers.  Pass 1 writes pages.json; pass 2 reads it.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import tempfile

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, HRFlowable, PageBreak,
                                PageTemplate, Paragraph, Preformatted, Spacer, Table,
                                TableStyle, NextPageTemplate)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = os.path.join(ROOT, "cs-fundamentals-interview-textbook")
OUT_DEFAULT = os.path.join(BOOK, "Computer-Science-Fundamentals-Interview-Textbook.pdf")

PAGE_W, PAGE_H = A4
MARGIN_X = 46
MARGIN_TOP = 60
MARGIN_BOTTOM = 52
FRAME_W = PAGE_W - 2 * MARGIN_X

NAVY = colors.HexColor("#12355B")
ACCENT = colors.HexColor("#1F6FB2")
GRAY = colors.HexColor("#5A6672")
LIGHT_RULE = colors.HexColor("#C9D2DC")
CODE_BG = colors.HexColor("#F6F7F3")
CODE_BORDER = colors.HexColor("#DDE3E8")
TABLE_ALT = colors.HexColor("#F7F9FB")
QUOTE_BG = colors.HexColor("#F2F5F8")
BODY_INK = colors.HexColor("#1A1A1A")

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
DEJAVU = "DejaVu"
DEJAVU_BOLD = "DejaVu-Bold"
DEJAVU_OBLIQUE = "DejaVu-Oblique"
DEJAVU_BOLD_OBLIQUE = "DejaVu-BoldOblique"
MONO = "Mono"
MONO_BOLD = "Mono-Bold"

LINK_MAP: dict[str, str] = {}

BOOK_TITLE = "Computer Science Fundamentals for Software Engineering Interviews"
COVER_TAGLINE = "A mechanism-first textbook for SDE, backend, Java, and full-stack interviews"
COVER_EDITION = "Draft edition · December 2026 · Markdown source in the accompanying repository"
COVER_LINES = ["Computer Science", "Fundamentals for", "Software Engineering", "Interviews"]
COVER_SUBJECTS = "Operating Systems  ·  Database Management Systems  ·  Computer Networks"
COVER_CONTENTS_TITLE = "WHAT THIS BOOK CONTAINS"
COVER_ITEMS = [
    "Part I — Operating Systems: processes, scheduling, synchronization, memory, I/O, and the JVM",
    "Part II — Databases: SQL, normalization, indexing, transactions, isolation, and backend integration",
    "Part III — Computer Networks: layering, TCP and UDP, HTTP and TLS, DNS, and service architecture",
    "Part IV — Interview Mastery: 100 core questions, 50 tricky follow-ups, mock interviews",
]


# --------------------------------------------------------------------------- #
# Fonts
# --------------------------------------------------------------------------- #
def register_fonts(cache_dir: str) -> None:
    pdfmetrics.registerFont(TTFont(DEJAVU, os.path.join(FONT_DIR, "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont(DEJAVU_BOLD, os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont(MONO, os.path.join(FONT_DIR, "DejaVuSansMono.ttf")))
    pdfmetrics.registerFont(TTFont(MONO_BOLD, os.path.join(FONT_DIR, "DejaVuSansMono-Bold.ttf")))
    oblique_path = os.path.join(cache_dir, "DejaVuSans-Oblique.ttf")
    bold_oblique_path = os.path.join(cache_dir, "DejaVuSans-BoldOblique.ttf")
    if not os.path.exists(oblique_path) or not os.path.exists(bold_oblique_path):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from make_oblique import make

        if not os.path.exists(oblique_path):
            make(os.path.join(FONT_DIR, "DejaVuSans.ttf"), oblique_path, 0.20)
        if not os.path.exists(bold_oblique_path):
            make(os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf"), bold_oblique_path, 0.20)
    pdfmetrics.registerFont(TTFont(DEJAVU_OBLIQUE, oblique_path))
    pdfmetrics.registerFont(TTFont(DEJAVU_BOLD_OBLIQUE, bold_oblique_path))
    pdfmetrics.registerFontFamily(DEJAVU, normal=DEJAVU, bold=DEJAVU_BOLD,
                                  italic=DEJAVU_OBLIQUE, boldItalic=DEJAVU_BOLD_OBLIQUE)
    pdfmetrics.registerFontFamily(MONO, normal=MONO, bold=MONO_BOLD,
                                  italic=MONO, boldItalic=MONO_BOLD)


# --------------------------------------------------------------------------- #
# Markdown parsing
# --------------------------------------------------------------------------- #
TOKEN_RE = re.compile(r"(`[^`]+`)|(\*\*.+?\*\*)|(\*[^*\n]+?\*)|(\[[^\]]*\]\([^)]*\))")
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
HR_RE = re.compile(r"^\s*(?:\*{3,}|-{3,}|_{3,})\s*$")
UL_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
OL_RE = re.compile(r"^(\s*)\d+\.\s+(.*)$")


def strip_markup(text: str) -> str:
    text = re.sub(r"`[^`]*`", "", text)
    text = re.sub(r"\*\*|__|\*|\[|\]|\(|\)", "", text)
    return text.strip()


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def esc_attr(text: str) -> str:
    return esc(text).replace('"', "&quot;")


def inline(text: str, link_map: dict | None = None) -> str:
    link_map = LINK_MAP if link_map is None else link_map
    out = []
    for part in TOKEN_RE.split(text):
        if not part:
            continue
        if part.startswith("`") and part.endswith("`") and len(part) >= 2:
            out.append('<font name="Mono" size="8.0" color="#1B3A5C">%s</font>'
                       % esc(part[1:-1]))
        elif part.startswith("**") and part.endswith("**") and len(part) > 4:
            out.append("<b>%s</b>" % inline(part[2:-2], link_map))
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            out.append("<i>%s</i>" % inline(part[1:-1], link_map))
        elif part.startswith("[") and "](" in part:
            match = LINK_RE.match(part)
            if match:
                label, href = match.group(1), match.group(2)
                if href.startswith(("http://", "https://")):
                    out.append('<link href="%s" color="#1F6FB2">%s</link>'
                               % (esc_attr(href), inline(label, link_map)))
                elif href in link_map:
                    out.append('<link href="#%s" color="#1F6FB2">%s</link>'
                               % (link_map[href], inline(label, link_map)))
                else:
                    out.append(inline(label, link_map))
            else:
                out.append(esc(part))
        else:
            out.append(esc(part))
    return "".join(out)


def fix_line(text: str) -> str:
    """Repair the two benign markdown glitches found in the source."""
    if text.endswith("**") and text.count("**") % 2 == 1:
        text = text[:-2].rstrip()
    if text.count("`") % 2 == 1:
        text = text.replace('`"', '"', 1)
    return text


def parse_table(lines: list[str]):
    rows, aligns = [], []
    for line in lines:
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
            aligns = ["l" if c.startswith(":") and c.endswith(":") else
                      "r" if c.endswith(":") else "l" for c in cells]
            continue
        rows.append(cells)
    return (rows, aligns) if rows else None


def parse_file(path: str) -> list[tuple]:
    blocks: list[tuple] = []
    lines = open(path, encoding="utf-8").read().split("\n")
    i, n = 0, len(lines)
    while i < n:
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("```"):
            i += 1
            code = []
            while i < n and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            blocks.append(("code", "\n".join(code)))
            continue
        heading = HEADING_RE.match(stripped)
        if heading:
            blocks.append(("h%d" % len(heading.group(1)), heading.group(2).strip()))
            i += 1
            continue
        if HR_RE.match(stripped):
            blocks.append(("hr", None))
            i += 1
            continue
        if stripped.startswith("|"):
            table_lines = []
            while i < n and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            parsed = parse_table(table_lines)
            if parsed:
                blocks.append(("table", parsed))
                continue
        if stripped.startswith(">"):
            quote = []
            while i < n and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            blocks.append(("quote", " ".join(q for q in quote if q)))
            continue
        ul = UL_RE.match(lines[i])
        ol = OL_RE.match(lines[i])
        if ul or ol:
            kind = "ul" if ul else "ol"
            items = []
            while i < n:
                m = UL_RE.match(lines[i]) if kind == "ul" else OL_RE.match(lines[i])
                if not m:
                    break
                items.append((len(m.group(1)) // 2, fix_line(m.group(2))))
                i += 1
            blocks.append((kind, items))
            continue
        blocks.append(("p", fix_line(stripped)))
        i += 1
    return blocks


# --------------------------------------------------------------------------- #
# Styles
# --------------------------------------------------------------------------- #
def build_styles() -> dict:
    return {
        "h1": ParagraphStyle("h1", fontName=DEJAVU_BOLD, fontSize=19, leading=23,
                             textColor=NAVY, spaceBefore=0, spaceAfter=2),
        "h2": ParagraphStyle("h2", fontName=DEJAVU_BOLD, fontSize=12.2, leading=15.5,
                             textColor=colors.HexColor("#1B4F7E"), spaceBefore=13,
                             spaceAfter=4, keepWithNext=1),
        "h3": ParagraphStyle("h3", fontName=DEJAVU_BOLD, fontSize=10.2, leading=13,
                             textColor=colors.HexColor("#2A5F8F"), spaceBefore=10,
                             spaceAfter=2.5, keepWithNext=1),
        "h4": ParagraphStyle("h4", fontName=DEJAVU_BOLD, fontSize=9.4, leading=12,
                             textColor=colors.HexColor("#33475B"), spaceBefore=8,
                             spaceAfter=2, keepWithNext=1),
        "body": ParagraphStyle("body", fontName=DEJAVU, fontSize=9.25, leading=13.3,
                               textColor=BODY_INK, spaceAfter=5.5,
                               alignment=TA_LEFT, splitLongWords=1),
        "bullet": ParagraphStyle("bullet", fontName=DEJAVU, fontSize=9.25, leading=13.1,
                                 textColor=BODY_INK, spaceAfter=2.6,
                                 leftIndent=17, bulletIndent=1, bulletFontName=DEJAVU,
                                 bulletFontSize=9.25),
        "num": ParagraphStyle("num", fontName=DEJAVU, fontSize=9.25, leading=13.1,
                              textColor=BODY_INK, spaceAfter=2.6,
                              leftIndent=20, firstLineIndent=-15),
        "quote": ParagraphStyle("quote", fontName=DEJAVU, fontSize=8.9, leading=12.6,
                                textColor=colors.HexColor("#2B3A4A"), backColor=QUOTE_BG,
                                borderColor=colors.HexColor("#D3DCE5"), borderWidth=0.5,
                                borderPadding=(6, 8, 6, 8), spaceBefore=3, spaceAfter=9),
        "code": ParagraphStyle("code", fontName=MONO, fontSize=7.05, leading=8.55,
                               textColor=colors.HexColor("#14212E"), backColor=CODE_BG,
                               borderColor=CODE_BORDER, borderWidth=0.4,
                               borderPadding=(5, 7, 5, 7), spaceBefore=3, spaceAfter=9),
        "table": ParagraphStyle("table", fontName=DEJAVU, fontSize=8.15, leading=10.6,
                                textColor=BODY_INK),
        "table_head": ParagraphStyle("table_head", fontName=DEJAVU_BOLD, fontSize=8.15,
                                     leading=10.6, textColor=colors.white),
        "toc_part": ParagraphStyle("toc_part", fontName=DEJAVU_BOLD, fontSize=10.5,
                                   leading=14, textColor=NAVY, spaceBefore=12),
        "toc_chapter": ParagraphStyle("toc_chapter", fontName=DEJAVU_BOLD, fontSize=9.3,
                                      leading=13, textColor=colors.HexColor("#14324F")),
        "toc_section": ParagraphStyle("toc_section", fontName=DEJAVU, fontSize=8.5,
                                      leading=11.2, textColor=colors.HexColor("#3A4A5A")),
        "toc_page": ParagraphStyle("toc_page", fontName=DEJAVU, fontSize=8.8, leading=12,
                                   textColor=GRAY, alignment=TA_CENTER),
        "divider_label": ParagraphStyle("divider_label", fontName=DEJAVU_BOLD, fontSize=11,
                                        leading=14, textColor=colors.HexColor("#9CC3E8")),
        "divider_body": ParagraphStyle("divider_body", fontName=DEJAVU, fontSize=10.5,
                                       leading=15.5, textColor=colors.HexColor("#2B3A4A")),
    }


# --------------------------------------------------------------------------- #
# Flowables
# --------------------------------------------------------------------------- #
def wrap_text(text: str, max_width: float, font: str, size: float) -> list[str]:
    words = text.split()
    lines, current = [], ""
    for word in words:
        trial = (current + " " + word).strip()
        if stringWidth(trial, font, size) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


class PartDivider(Flowable):
    """A full-width band introducing a part of the book."""

    def __init__(self, label, title, blurb, width=FRAME_W, height=300):
        Flowable.__init__(self)
        self.label, self.title, self.blurb = label, title, blurb
        self.width, self.height = width, height

    def wrap(self, avail_width, avail_height):
        return (self.width, self.height)

    def draw(self):
        c = self.canv
        band_h = 210
        c.setFillColor(NAVY)
        c.rect(0, self.height - band_h, self.width, band_h, stroke=0, fill=1)
        c.setFillColor(ACCENT)
        c.rect(0, self.height - band_h, self.width, 3, stroke=0, fill=1)
        c.setFillColor(colors.HexColor("#9CC3E8"))
        c.setFont(DEJAVU_BOLD, 11)
        c.drawString(34, self.height - 46, self.label.upper())
        c.setFillColor(colors.white)
        c.setFont(DEJAVU_BOLD, 26)
        for offset, line in enumerate(wrap_text(self.title, self.width - 64, DEJAVU_BOLD, 26)):
            c.drawString(32, self.height - 112 - offset * 32, line)
        c.setFillColor(colors.HexColor("#2B3A4A"))
        c.setFont(DEJAVU, 10.5)
        text_obj = c.beginText(34, self.height - band_h - 24)
        for chunk in wrap_text(self.blurb, self.width - 68, DEJAVU, 10.5):
            text_obj.textLine(chunk)
        c.drawText(text_obj)


def hrule(space_before=6, space_after=10, color=LIGHT_RULE, thickness=0.6):
    return HRFlowable(width="100%", thickness=thickness, color=color,
                      spaceBefore=space_before, spaceAfter=space_after)


def table_flowable(rows, aligns, styles):
    header, body = rows[0], rows[1:]
    ncols = max(len(r) for r in rows)
    widths = []
    for col in range(ncols):
        longest = 1
        for row in rows:
            if col < len(row):
                longest = max(longest, len(strip_markup(row[col])))
        widths.append(max(14, longest * 4.55 + 10))
    total = sum(widths)
    widths = [FRAME_W * w / total for w in widths]
    data = [[Paragraph(inline(c), styles["table_head"]) for c in header]]
    data[0] += [""] * (ncols - len(header))
    for row in body:
        cells = [Paragraph(inline(c), styles["table"]) for c in row]
        cells += [""] * (ncols - len(row))
        data.append(cells)
    tbl = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C6CFD8")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
        ("TOPPADDING", (0, 0), (-1, -1), 3.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
    ]
    if len(data) > 1:
        commands.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, TABLE_ALT]))
    for idx, align in enumerate(aligns[:ncols]):
        if align == "r":
            commands.append(("ALIGN", (idx, 0), (idx, -1), "RIGHT"))
        elif align == "c":
            commands.append(("ALIGN", (idx, 0), (idx, -1), "CENTER"))
    tbl.setStyle(TableStyle(commands))
    return tbl


def render_blocks(blocks, styles, chapter_key=None, path=None, page_break=True):
    story = []
    first_heading = True
    for kind, value in blocks:
        if kind.startswith("h") and kind[1:].isdigit():
            level = int(kind[1])
            if level == 1 and page_break:
                story.append(PageBreak())
            style = styles.get(kind, styles["h4"])
            text = value
            if level == 1 and text.startswith("Computer Science Fundamentals for"):
                text = "About This Book"
            para = Paragraph(inline(text), style)
            para._toc_level = min(level - 1, 3)
            para._toc_text = text
            para._toc_path = path
            para._chapter_key = chapter_key if level == 1 else None
            story.append(para)
            if level == 1:
                story.append(hrule(2, 12, ACCENT, 1.1))
            elif level == 2:
                story.append(Spacer(1, 2))
            first_heading = False
            continue
        if kind == "p":
            story.append(Paragraph(inline(value), styles["body"]))
        elif kind == "quote":
            story.append(Paragraph(inline(value), styles["quote"]))
        elif kind == "hr":
            story.append(hrule(8, 10))
        elif kind == "code":
            story.append(Preformatted(value, styles["code"]))
        elif kind in ("ul", "ol"):
            for indent, text in value:
                if kind == "ul":
                    story.append(Paragraph(inline(text), styles["bullet"], bulletText="•"))
                else:
                    style = styles["num"]
                    if indent:
                        style = ParagraphStyle("num%d" % indent, parent=style,
                                               leftIndent=20 + 18 * indent,
                                               firstLineIndent=-15)
                    story.append(Paragraph(inline(text), style))
        elif kind == "table":
            rows, aligns = value
            story.append(table_flowable(rows, aligns, styles))
            story.append(Spacer(1, 8))
    return story


# --------------------------------------------------------------------------- #
# Document template
# --------------------------------------------------------------------------- #
class TextbookDoc(BaseDocTemplate):
    def __init__(self, filename, **kwargs):
        BaseDocTemplate.__init__(self, filename, **kwargs)
        self.headings = []          # (level, text, page, path)
        self.current_h1 = ""
        frame = Frame(MARGIN_X, MARGIN_BOTTOM, FRAME_W,
                      PAGE_H - MARGIN_TOP - MARGIN_BOTTOM,
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
                      id="body")
        self.addPageTemplates([
            PageTemplate(id="cover", frames=[frame], onPage=self.cover_page),
            PageTemplate(id="body", frames=[frame], onPage=self.body_page),
        ])

    def cover_page(self, canv, doc):
        canv.saveState()
        canv.bookmarkPage("root")
        canv.addOutlineEntry("Cover", "root", level=0, closed=False)
        canv.setFillColor(NAVY)
        canv.rect(0, PAGE_H * 0.56, PAGE_W, PAGE_H * 0.44, stroke=0, fill=1)
        canv.setFillColor(ACCENT)
        canv.rect(0, PAGE_H * 0.56, PAGE_W, 4, stroke=0, fill=1)
        canv.setFillColor(colors.white)
        canv.setFont(DEJAVU_BOLD, 12)
        canv.drawString(MARGIN_X + 6, PAGE_H - 92, "COMPUTER SCIENCE  ·  INTERVIEW PREPARATION")
        canv.setFont(DEJAVU_BOLD, 33)
        y = PAGE_H - 150
        for line in COVER_LINES:
            canv.drawString(MARGIN_X + 6, y, line)
            y -= 38
        canv.setFont(DEJAVU, 12.5)
        canv.setFillColor(colors.HexColor("#CFE0F0"))
        canv.drawString(MARGIN_X + 6, PAGE_H - 300, COVER_SUBJECTS)
        canv.setFillColor(colors.HexColor("#E8EEF5"))
        canv.setFont(DEJAVU, 10.5)
        canv.drawString(MARGIN_X + 6, PAGE_H - 326, COVER_TAGLINE)
        canv.setFillColor(colors.HexColor("#1A4269"))
        canv.rect(0, 0, PAGE_W, PAGE_H * 0.56 - 4, stroke=0, fill=1)
        canv.setFillColor(colors.white)
        canv.setFont(DEJAVU_BOLD, 11)
        canv.drawString(MARGIN_X + 6, PAGE_H * 0.56 - 96, COVER_CONTENTS_TITLE)
        canv.setFont(DEJAVU, 10)
        canv.setFillColor(colors.HexColor("#D5E3F0"))
        items = COVER_ITEMS
        y = PAGE_H * 0.56 - 136
        for item in items:
            canv.setFont(DEJAVU, 9.6)
            for offset, line in enumerate(wrap_text(item, 392, DEJAVU, 9.6)):
                canv.drawString(MARGIN_X + 6 + (0 if offset == 0 else 20), y - offset * 12.5,
                                line if offset else "•  " + line)
            y -= 12.5 * (len(wrap_text(item, 392, DEJAVU, 9.6)) + 1)
        canv.setFont(DEJAVU, 9)
        canv.setFillColor(colors.HexColor("#B9CDE0"))
        canv.drawString(MARGIN_X + 6, 52, COVER_EDITION)
        canv.restoreState()

    def body_page(self, canv, doc):
        canv.saveState()
        if doc.page > 1:
            canv.setStrokeColor(LIGHT_RULE)
            canv.setLineWidth(0.5)
            canv.line(MARGIN_X, 42, PAGE_W - MARGIN_X, 42)
            canv.setFont(DEJAVU, 7.3)
            canv.setFillColor(GRAY)
            canv.drawString(MARGIN_X, 30, BOOK_TITLE)
            total = getattr(doc, "total_pages", None)
            label = "Page %d" % doc.page
            if total:
                label += " of %d" % total
            canv.drawRightString(PAGE_W - MARGIN_X, 30, label)
        canv.restoreState()

    def afterFlowable(self, flowable):
        level = getattr(flowable, "_toc_level", None)
        if level is None or level > 1:
            return
        key = getattr(flowable, "_chapter_key", None)
        if key is None:
            key = "s%d" % len(self.headings)
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(flowable._toc_text, key, level=min(level + 1, 3),
                                  closed=False)
        if level <= 1:
            self.headings.append((level, flowable._toc_text, self.page,
                                  getattr(flowable, "_toc_path", "")))
        if level == 0:
            self.current_h1 = flowable._toc_text


# --------------------------------------------------------------------------- #
# Book assembly
# --------------------------------------------------------------------------- #
FRONT_MATTER = [
    ("README.md", "About This Book"),
    ("HOW-TO-USE.md", None),
    ("INTERVIEW-FRAMEWORK.md", None),
]
PARTS = [
    ("01-operating-systems", "Part I", "Operating Systems",
     "The kernel, processes, scheduling, synchronization, memory, and the boundary between Java and the OS."),
    ("02-databases", "Part II", "Database Management Systems",
     "Relational modeling, SQL, indexes, transactions, isolation, and the engineering decisions behind a backend."),
    ("03-networking", "Part III", "Computer Networks",
     "Layering, addressing, transport protocols, HTTP and TLS, name resolution, and service architecture."),
    ("04-interview-mastery", "Part IV", "Interview Mastery",
     "The question bank, tricky follow-ups, backend synthesis, project connections, mock interviews, and revision sheets."),
]


def chapter_paths():
    return [p for dirname, *_ in PARTS
            for p in sorted(glob.glob(os.path.join(BOOK, dirname, "*.md")))]


def scan_headings(paths):
    out = []
    for path in paths:
        for kind, value in parse_file(path):
            if kind == "h1":
                text = value
                if path.endswith("README.md") and text.startswith("Computer Science Fundamentals"):
                    text = "About This Book"
                out.append((0, text, path))
            elif kind == "h2":
                out.append((1, value, path))
    return out


FRONT_KEYS = {"README.md": "front0", "HOW-TO-USE.md": "front1",
              "INTERVIEW-FRAMEWORK.md": "front2"}


def chapter_key_for(path):
    for dirname, *_ in PARTS:
        directory = os.path.join(BOOK, dirname)
        if os.path.dirname(path) == directory:
            index = sorted(glob.glob(os.path.join(directory, "*.md"))).index(path)
            return "%s%d" % (dirname.split("-")[0], index)
    return FRONT_KEYS.get(os.path.basename(path))


def section_key_map(headings):
    mapping, counter = {}, 0
    for level, text, path in headings:
        if level <= 1:
            counter += 1
            if level == 1:
                mapping[(path, text)] = "s%d" % (counter - 1)
    return mapping


def build_toc_rows(headings, pages):
    section_keys = section_key_map(headings)
    rows = [("part", "Front Matter", None, None)]
    for level, text, path in headings:
        if path.endswith(("README.md", "HOW-TO-USE.md", "INTERVIEW-FRAMEWORK.md")):
            rows.append(("chapter", text, pages.get((path, text)),
                         chapter_key_for(path)))
    for dirname, label, title, _blurb in PARTS:
        rows.append(("part", "%s — %s" % (label, title), None, None))
        for level, text, path in headings:
            if os.path.dirname(path) == os.path.join(BOOK, dirname):
                if level == 0:
                    rows.append(("chapter", text, pages.get((path, text)),
                                 chapter_key_for(path)))
                else:
                    rows.append(("section", text, pages.get((path, text)),
                                 section_keys.get((path, text))))
    return rows


def toc_flowables(rows, styles):
    story = [Paragraph("Contents", ParagraphStyle(
        "toc_title", fontName=DEJAVU_BOLD, fontSize=22, leading=26,
        textColor=NAVY, spaceAfter=4))]
    story.append(hrule(2, 14, ACCENT, 1.1))
    story.append(Paragraph(
        "Chapters are grouped by part; section entries follow the chapter headings. "
        "Every technical chapter ends with a numbered question bank, and each subject "
        "closes with scenario questions.",
        ParagraphStyle("toc_note", fontName=DEJAVU, fontSize=9, leading=13,
                       textColor=GRAY, spaceAfter=12)))
    data = []
    for kind, label, page, key in rows:
        if kind == "part":
            data.append([Paragraph(label, styles["toc_part"]), ""])
            continue
        body = inline(label)
        if key:
            colour = "#14324F" if kind == "chapter" else "#3A4A5A"
            body = '<link href="#%s" color="%s">%s</link>' % (key, colour, body)
        style = styles["toc_chapter"] if kind == "chapter" else styles["toc_section"]
        data.append([Paragraph(body, style),
                     Paragraph(str(page) if page else "—", styles["toc_page"])])
    tbl = Table(data, colWidths=[FRAME_W - 44, 44], hAlign="LEFT")
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0.6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0.6),
    ]))
    story.append(tbl)
    return story


def build_pdf(out_path, pages=None, total_pages=None):
    styles = build_styles()
    for dirname, *_ in PARTS:
        for index, path in enumerate(sorted(glob.glob(os.path.join(BOOK, dirname, "*.md")))):
            key = "%s%d" % (dirname.split("-")[0], index)
            LINK_MAP[os.path.relpath(path, BOOK)] = key
            LINK_MAP[os.path.basename(path)] = key
    for name, key in FRONT_KEYS.items():
        LINK_MAP[name] = key
    story = [NextPageTemplate("body"), PageBreak()]

    headings = scan_headings([os.path.join(BOOK, name) for name, _ in FRONT_MATTER] + chapter_paths())
    story.extend(toc_flowables(build_toc_rows(headings, pages or {}), styles))
    story.append(PageBreak())

    # Front matter
    for filename, label in FRONT_MATTER:
        path = os.path.join(BOOK, filename)
        blocks = parse_file(path)
        if filename == "README.md":
            blocks = [("h1", label)] + blocks[1:]
        story.extend(render_blocks(blocks, styles, page_break=False, path=path,
                                   chapter_key=FRONT_KEYS.get(filename)))

    # Parts and chapters
    for dirname, label, title, blurb in PARTS:
        part_paths = [p for p in chapter_paths() if os.path.dirname(p) == os.path.join(BOOK, dirname)]
        story.append(PageBreak())
        story.append(PartDivider(label, title, blurb))
        for index, path in enumerate(part_paths):
            key = "%s%d" % (dirname.split("-")[0], index)
            story.extend(render_blocks(parse_file(path), styles,
                                       chapter_key=key, path=path))

    doc = TextbookDoc(out_path, pagesize=A4, leftMargin=MARGIN_X, rightMargin=MARGIN_X,
                      topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOTTOM,
                      title="Computer Science Fundamentals for Software Engineering Interviews",
                      author="Textbook project",
                      subject="Operating systems, database management systems, computer networks",
                      creator="Markdown to PDF builder")
    doc.total_pages = total_pages
    doc.build(story)
    return doc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=OUT_DEFAULT)
    parser.add_argument("--pages", default=None, help="page map from a previous pass")
    parser.add_argument("--emit-pages", default=None, help="write page map for the next pass")
    parser.add_argument("--cache-dir", default=None)
    args = parser.parse_args()

    cache_dir = args.cache_dir or tempfile.mkdtemp(prefix="textbook-fonts-")
    register_fonts(cache_dir)

    pages = {}
    if args.pages and os.path.exists(args.pages):
        with open(args.pages) as fh:
            raw = json.load(fh)
        for key, value in raw.items():
            path, _, text = key.rpartition("\x00")
            pages[(path, text)] = value

    doc = build_pdf(args.out, pages=pages)
    if args.emit_pages:
        payload = {}
        for level, text, page, path in doc.headings:
            payload[path + "\x00" + text] = page
        with open(args.emit_pages, "w") as fh:
            json.dump(payload, fh, indent=1)
    print("wrote %s (%d pages)" % (args.out, doc.page))


if __name__ == "__main__":
    main()
