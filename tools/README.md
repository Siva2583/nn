# PDF build tooling

`build_textbook_pdf.py` renders the Markdown textbook in
`../cs-fundamentals-interview-textbook/` into a single bookmarked PDF.

```bash
python3 tools/build_textbook_pdf.py --out /tmp/pass1.pdf --emit-pages /tmp/pages1.json
python3 tools/build_textbook_pdf.py --out /tmp/pass2.pdf --pages /tmp/pages1.json
```

Pass 1 records the page number of every chapter and section heading; pass 2
rebuilds with a two-level table of contents (with page numbers and internal
links), PDF bookmarks, and "Page N of M" footers. `make_oblique.py` derives an
oblique face from DejaVu Sans because the sandbox ships no italic cut; the
derived font is cached in a temporary directory.

Requirements: `reportlab`, `fonttools`, and DejaVu fonts (standard on most
Linux distributions). No browser or LaTeX toolchain is needed.

`build_study_plan_pdf.py` renders `condensed-textbook/STUDY-PLAN.md` as a standalone printable PDF using the same styles and page template.
