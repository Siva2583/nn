#!/usr/bin/env python3
"""Render STUDY-PLAN.md as a standalone printable PDF."""

import os
import build_textbook_pdf as B

BOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "condensed-textbook")
SRC = os.path.join(BOOK, "STUDY-PLAN.md")
OUT = os.path.join(BOOK, "Seven-Day-Interview-Plan.pdf")

B.BOOK = BOOK
B.BOOK_TITLE = "Seven-Day Interview Plan — Condensed Edition"
B.COVER_LINES = ["Seven-Day", "Interview", "Study Plan"]
B.COVER_TAGLINE = "A two-hour-a-day schedule built on the condensed edition"
B.COVER_EDITION = "Companion to Computer-Science-Fundamentals-Condensed.pdf"
B.COVER_SUBJECTS = "Seven days  ·  Three subjects  ·  One interview"
B.COVER_CONTENTS_TITLE = "WHAT THE SEVEN DAYS COVER"
B.COVER_ITEMS = [
    "Day 1 — OS foundations, processes, and scheduling",
    "Day 2 — SQL, joins, and transaction guarantees",
    "Day 3 — Layering, addressing, and TCP/UDP",
    "Day 4 — Synchronization, condition variables, deadlock",
    "Day 5 — Normalization, indexes, and isolation levels",
    "Day 6 — Memory, I/O, replication, and backend integration",
    "Day 7 — HTTP, TLS, DNS, and service security",
]


def main():
    cache = "/tmp/condensed-fonts"
    os.makedirs(cache, exist_ok=True)
    B.register_fonts(cache)
    styles = B.build_styles()
    story = [B.NextPageTemplate("body"), B.PageBreak()]
    story.extend(B.render_blocks(B.parse_file(SRC), styles, page_break=False, path=SRC))
    doc = B.TextbookDoc(OUT, pagesize=B.A4, leftMargin=B.MARGIN_X, rightMargin=B.MARGIN_X,
                        topMargin=B.MARGIN_TOP, bottomMargin=B.MARGIN_BOTTOM,
                        title="Seven-Day Interview Plan — Condensed Edition",
                        author="Textbook project",
                        subject="Study schedule for the condensed interview textbook")
    doc.build(story)
    print("wrote", OUT, "pages:", doc.page)


if __name__ == "__main__":
    main()
