#!/usr/bin/env python3
"""Build the condensed edition PDF using the shared renderer."""

import os
import sys

import build_textbook_pdf as B

BOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "condensed-textbook")
OUT = os.path.join(BOOK, "Computer-Science-Fundamentals-Condensed.pdf")

B.BOOK = BOOK
B.PARTS = [
    ("01-operating-systems", "Part I", "Operating Systems",
     "The kernel, processes, scheduling, synchronization, memory, and the JVM boundary — compressed."),
    ("02-databases", "Part II", "Database Management Systems",
     "Relations, SQL, normalization, indexes, transactions, isolation, and backend integration."),
    ("03-networking", "Part III", "Computer Networks",
     "Layering, addressing, transport, HTTP and TLS, name resolution, and service architecture."),
    ("04-interview-mastery", "Part IV", "Interview Drills",
     "A fifty-question bank, tricky follow-ups, backend synthesis, one mock interview, and revision sheets."),
]
B.BOOK_TITLE = "Computer Science Fundamentals — Condensed Edition"
B.COVER_TAGLINE = "The essentials of operating systems, databases, and networks — without the long-form exposition"
B.COVER_EDITION = "Condensed edition · December 2026 · Companion to the full textbook"

B.FRONT_MATTER = [
    ("README.md", "Overview"),
    ("HOW-TO-USE.md", None),
    ("TABLE-OF-CONTENTS.md", None),
]


def main():
    cache = "/tmp/condensed-fonts"
    os.makedirs(cache, exist_ok=True)
    B.register_fonts(cache)
    pages = {}
    import json
    if os.path.exists("/tmp/condensed-pages.json"):
        with open("/tmp/condensed-pages.json") as fh:
            raw = json.load(fh)
        for key, value in raw.items():
            path, _, text = key.rpartition("\x00")
            pages[(path, text)] = value
    doc = B.build_pdf(OUT, pages=pages)
    with open("/tmp/condensed-pages.json", "w") as fh:
        json.dump({path + "\x00" + text: page for _, text, page, path in doc.headings}, fh, indent=1)
    print("wrote", OUT, "pages:", doc.page)


if __name__ == "__main__":
    main()
