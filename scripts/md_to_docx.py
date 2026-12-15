"""Convert the report's Markdown sections into a Word document.

  python scripts/md_to_docx.py report/build/sections-1-2.docx report/01-introduction.md report/02-architecture.md
  python scripts/md_to_docx.py --page-breaks out.docx a.md b.md     # each file starts a new page

Supports what the report files use: # headings, paragraphs, - and 1. lists,
pipe tables, ``` code blocks, ![caption](image.png) figures, **bold**,
*italic*, `code` and [text](url) links. Needs python-docx (requirements-dev.txt).
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))")
TEAL = RGBColor(0x0F, 0x61, 0x70)
TEXT_WIDTH_CM = 16.4      # A4 width minus 2.3 cm margins


def new_document():
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)          # A4
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, side, Cm(2.3))
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = "Calibri", Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    for level, size in ((1, 16), (2, 13), (3, 11.5)):
        style = doc.styles[f"Heading {level}"]
        style.font.name, style.font.size, style.font.bold = "Calibri", Pt(size), True
        style.font.color.rgb = TEAL if level < 3 else RGBColor(0x16, 0x23, 0x2B)
        style.paragraph_format.space_before = Pt(14 if level == 1 else 10)
        style.paragraph_format.space_after = Pt(4)
        style.paragraph_format.keep_with_next = True
    return doc


def add_inline(paragraph, text, bold=False):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(9.5)
        elif part.startswith("[") and "](" in part:
            label, url = part[1:-1].split("](", 1)
            label = label.strip("`")
            run = paragraph.add_run(label if not url.startswith("http") or label == url else f"{label} ({url})")
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            run.italic = True
        else:
            run = paragraph.add_run(part)
        if bold:
            run.bold = True


def shade(cell, hex_fill):
    props = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    props.append(shd)


def add_table(doc, rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    header, body = cells[0], [r for r in cells[2:]]
    table = doc.add_table(rows=1 + len(body), cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    # Column widths follow the longest text in each column (clamped), so short
    # ID columns don't take as much space as description columns.
    columns = [[r[c] if c < len(r) else "" for r in [header] + body] for c in range(len(header))]
    weights = [min(max(max(len(t) for t in col), 9), 55) for col in columns]
    widths_cm = [TEXT_WIDTH_CM * w / sum(weights) for w in weights]
    # Never narrower than the longest word (about 0.2 cm per character at 9.5 pt plus padding),
    # capped so long paths and URLs, which may wrap anyway, don't claim the whole table.
    floors = [min(max(len(word) for t in col for word in (t.replace("`", "").replace("*", "").split() or [""]))
                  * 0.2 + 0.45, 3.0)
              for col in columns]
    short = {c for c, (w, f) in enumerate(zip(widths_cm, floors)) if w < f}
    if short and sum(floors[c] for c in short) < TEXT_WIDTH_CM:
        spare = TEXT_WIDTH_CM - sum(floors[c] for c in short)
        rest = sum(widths_cm[c] for c in range(len(columns)) if c not in short)
        widths_cm = [floors[c] if c in short else widths_cm[c] * spare / rest for c in range(len(columns))]
    widths = [Cm(w) for w in widths_cm]
    # Set the table grid as well as each cell: LibreOffice and Google Docs lay a
    # table out from its grid, and python-docx creates the grid with equal columns.
    for column, width in zip(table.columns, widths):
        column.width = width
    for row_index, row in enumerate([header] + body):
        for col_index in range(len(header)):
            cell = table.rows[row_index].cells[col_index]
            cell.width = widths[col_index]
            cell.text = ""
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            add_inline(paragraph, row[col_index] if col_index < len(row) else "", bold=row_index == 0)
            for run in paragraph.runs:
                run.font.size = Pt(9.5)
            if row_index == 0:
                shade(cell, "E6F2F3")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_figure(doc, alt, path, base, figure_no):
    image = (base / path).resolve()
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(image), width=Cm(TEXT_WIDTH_CM))
    caption = doc.add_paragraph()
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = caption.add_run(f"Figure {figure_no}. {alt}")
    run.italic = True
    run.font.size = Pt(9.5)


BLOCK_START = re.compile(r"\s*([-*] |\d+\. |#|\||```|> |!\[)")


def list_item(lines, i, first):
    """A list item's text with its wrapped continuation lines joined on.

    Returns (text, index of the item's last line). Continuation = the following
    non-blank lines that don't start a new block. Without this, each wrapped
    line of a bullet became a separate plain paragraph in Word.
    """
    parts = [first.strip()]
    while i + 1 < len(lines) and lines[i + 1].strip() and not BLOCK_START.match(lines[i + 1]):
        i += 1
        parts.append(lines[i].strip())
    return " ".join(parts), i


def convert(doc, markdown, base, state):
    text = re.sub(r"<!--.*?-->", "", markdown, flags=re.S)
    lines = text.splitlines()
    i, paragraph_lines = 0, []

    def flush():
        if paragraph_lines:
            add_inline(doc.add_paragraph(), " ".join(l.strip() for l in paragraph_lines))
            paragraph_lines.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("```"):
            flush()
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.left_indent = Cm(0.5)
                run = p.add_run(lines[i])
                run.font.name, run.font.size = "Consolas", Pt(8.5)
                i += 1
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
        elif not stripped or stripped == "---":
            flush()
        elif stripped.startswith("#"):
            flush()
            level = len(stripped) - len(stripped.lstrip("#"))
            doc.add_heading(stripped[level:].strip(), level=min(level, 3))
        elif stripped.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i])
                i += 1
            add_table(doc, rows)
            continue
        elif m := re.match(r"!\[([^\]]*)\]\(([^)]+)\)", stripped):
            flush()
            state["figure"] += 1
            add_figure(doc, m.group(1), m.group(2), base, state["figure"])
        elif re.match(r"[-*] ", stripped):
            flush()
            item, i = list_item(lines, i, stripped[2:])
            add_inline(doc.add_paragraph(style="List Bullet"), item)
        elif m := re.match(r"(\d+)\. (.*)", stripped):
            # Numbered by hand: Word's shared "List Number" numbering would keep
            # counting across every list in the document.
            flush()
            item, i = list_item(lines, i, m.group(2))
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.5)
            p.paragraph_format.space_after = Pt(3)
            add_inline(p, f"{m.group(1)}. {item}")
        elif stripped.startswith("> "):
            flush()
            p = doc.add_paragraph()
            add_inline(p, stripped[2:])
            for run in p.runs:
                run.italic = True
        else:
            paragraph_lines.append(line)
        i += 1
    flush()


def build(out, sources, page_breaks=False):
    """Write one .docx from several Markdown files, optionally starting each on a new page."""
    doc = new_document()
    state = {"figure": 0}
    for index, source in enumerate(sources):
        source = Path(source)
        if page_breaks and index:
            doc.add_page_break()
        convert(doc, source.read_text(encoding="utf-8"), source.parent, state)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out)
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    page_breaks = "--page-breaks" in args
    args = [a for a in args if a != "--page-breaks"]
    if len(args) < 2:
        sys.exit(__doc__)
    print(build(args[0], args[1:], page_breaks=page_breaks))
