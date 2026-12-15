"""Check the research decision records against the brief (section 6) and
compile them into the report's "Research and trade-offs" section (task 1.9).

  python scripts/check_decision_records.py                    # check only
  python scripts/check_decision_records.py --compile          # + report/04-research-and-tradeoffs.md
  python scripts/check_decision_records.py --compile --docx   # + report/build/04-research-and-tradeoffs.docx

Reads docs/decisions/D*.md. A record passes when it has all seven fields,
at least two alternatives, at least one source URL, every evidence bullet
labelled [measured], [estimated] or [opinion], and no TODO left. The set
passes when at least three records pass and one of them has a measurement.
Exit code: 0 if the set passes, 1 otherwise.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECISIONS = ROOT / "docs" / "decisions"
REPORT_MD = ROOT / "report" / "04-research-and-tradeoffs.md"
REPORT_DOCX = ROOT / "report" / "build" / "04-research-and-tradeoffs.docx"

FIELDS = ["Decision question", "Alternatives", "Criteria", "Sources", "Evidence",
          "Choice and justification", "Limitations"]
LABELS = ("[measured]", "[estimated]", "[opinion]")
MIN_RECORDS = 3
# Page model for the compiled section (md_to_docx: A4, 2.3 cm margins, Calibri 11).
# Calibrated 2026-12-15 against LibreOffice PDF renders of D1, D3 and D4: the
# estimate was within 0.1 page of the real length and never shorter.
PAGE_HEIGHT_PT = 711          # usable A4 height
LINE_PT, PARAGRAPH_GAP_PT, HEADING_PT, TABLE_ROW_PT = 13.5, 6, 32, 16
CHARS_PER_LINE, CHARS_PER_BULLET_LINE = 100, 92


def parse(path):
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
    title = next((l[2:].strip() for l in text.splitlines() if l.startswith("# ")), path.stem)
    sections, current = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current:
            sections[current].append(line)
    return {"path": path, "title": title, "text": text,
            "sections": {k: "\n".join(v).strip() for k, v in sections.items()}}


def bullets(block):
    """List items in a Markdown block, each with its wrapped continuation lines joined on.

    A line continues the current item if it follows it directly, or if it is
    indented after a blank line (as Markdown renders it). Without this, a bullet
    written over several lines was cut after its first line.
    """
    items, in_item, previous_blank = [], False, False
    for line in block.splitlines():
        stripped = line.strip()
        if re.match(r"\s*[-*] ", line):
            items.append(stripped[2:].strip())
            in_item = True
        elif re.match(r"\s*\d+\. ", line):
            in_item = False
        elif stripped and in_item and (not previous_blank or line[:1].isspace()):
            items[-1] += " " + stripped
        elif stripped:
            in_item = False
        previous_blank = not stripped
    return items


def estimated_pages(record):
    """Approximate length of the record as compiled into section 4.

    Counts each field heading, each paragraph or list item by the lines it wraps
    to, and each table row. Word counts alone misjudged it (short bullet lines and
    long URLs take more room than their words suggest).
    """
    height = 0
    for field in FIELDS:
        height += HEADING_PT
        items = []
        for line in record["sections"].get(field, "").splitlines():
            text = line.strip()
            if not text:
                items.append(None)
            elif text.startswith("|"):
                if not re.match(r"\|[-| :]+\|$", text):
                    items.append(("row", text))
            elif re.match(r"([-*]|\d+\.) ", text):
                items.append(("item", text))
            elif not items or items[-1] is None or items[-1][0] == "row":
                items.append(("paragraph", text))
            else:
                items[-1] = (items[-1][0], items[-1][1] + " " + text)
        for item in filter(None, items):
            kind, text = item
            if kind == "row":
                height += TABLE_ROW_PT
                continue
            width = CHARS_PER_BULLET_LINE if kind == "item" else CHARS_PER_LINE
            lines = -(-len(re.sub(r"\*\*|`", "", text)) // width)
            height += lines * LINE_PT + PARAGRAPH_GAP_PT
    return height / PAGE_HEIGHT_PT


def check(record):
    problems, warnings, s = [], [], record["sections"]
    for field in FIELDS:
        if not s.get(field):
            problems.append(f"missing or empty section '{field}'")
    if "TODO" in record["text"]:
        problems.append("unfinished: TODO left in the text")
    alternatives = bullets(s.get("Alternatives", "")) or re.findall(r"^\d+\.", s.get("Alternatives", ""), re.M)
    if len(alternatives) < 2:
        problems.append(f"needs at least 2 alternatives (found {len(alternatives)})")
    if not re.search(r"https?://", s.get("Sources", "")):
        problems.append("needs at least one source with a URL")
    evidence = bullets(s.get("Evidence", ""))
    if not evidence:
        problems.append("needs evidence bullets labelled [measured]/[estimated]/[opinion]")
    unlabelled = [e for e in evidence if not e.lower().startswith(LABELS)]
    if unlabelled:
        problems.append(f"{len(unlabelled)} evidence bullet(s) not labelled, e.g. '{unlabelled[0][:60]}'")
    question = s.get("Decision question", "")
    if question and not question.rstrip().endswith("?"):
        warnings.append("decision question should be one sentence ending with '?'")
    pages = estimated_pages(record)
    if pages > 1:
        warnings.append(f"about {pages:.1f} pages when compiled; the brief asks for one page or less")
    record["measured"] = any(e.lower().startswith("[measured]") for e in evidence)
    record["problems"], record["warnings"] = problems, warnings
    return record


def first_sentence(text, min_chars=25):
    """The first sentence of text, extended by the next ones while it is shorter
    than min_chars (so a choice written as "**D.** It is the only option..." is
    not summarised as just "D.")."""
    text = re.sub(r"\*\*|`", "", text.strip()).replace("\n", " ")
    sentences = re.findall(r".+?[.!?](?=\s|$)", text)
    if not sentences:
        return text
    summary = sentences[0]
    for sentence in sentences[1:]:
        if len(summary) >= min_chars:
            break
        summary += sentence
    return summary.strip()


def summary_row(record):
    s = record["sections"]
    measured = next((e for e in bullets(s.get("Evidence", "")) if e.lower().startswith("[measured]")), "")
    measured = re.sub(r"^\[measured\]\s*", "", measured, flags=re.I)
    if len(measured) > 140:
        measured = measured[:137].rsplit(" ", 1)[0] + "…"
    return (f"| {record['title']} | {first_sentence(s.get('Decision question', ''))} "
            f"| {first_sentence(s.get('Choice and justification', ''))} | {measured or '—'} |")


def compile_section(records):
    ready = [r for r in records if not r["problems"]]
    pending = [r for r in records if r["problems"]]
    out = [
        "# 4. Research and trade-offs",
        "",
        "We investigated the design decisions below before building. Each record compares at least two "
        "feasible alternatives against stated criteria, cites official documentation, and labels every "
        "piece of evidence as measured (we ran it), estimated (calculated or looked up) or opinion.",
        "",
        "| Record | Question | Choice | Key measurement |",
        "|---|---|---|---|",
        *[summary_row(r) for r in ready],
        "",
    ]
    if pending:
        out += ["> Pending (not yet complete): " + ", ".join(r["title"] for r in pending), ""]
    for number, record in enumerate(ready, start=1):
        out += [f"## 4.{number} {record['title']}", ""]
        for field in FIELDS:
            out += [f"### {field}", "", record["sections"][field], ""]
    return "\n".join(out).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--compile", action="store_true", help="write report/04-research-and-tradeoffs.md")
    parser.add_argument("--docx", action="store_true", help="also write a .docx (needs python-docx)")
    args = parser.parse_args()

    records = [check(parse(p)) for p in sorted(DECISIONS.glob("D*.md"))]
    for r in records:
        status = "OK  " if not r["problems"] else "FAIL"
        print(f"{status} {r['path'].name}  ({r['title']})")
        for p in r["problems"]:
            print(f"       - {p}")
        for w in r["warnings"]:
            print(f"       ~ {w}")

    complete = [r for r in records if not r["problems"]]
    set_problems = []
    if len(complete) < MIN_RECORDS:
        set_problems.append(f"{len(complete)} complete record(s); the brief requires at least {MIN_RECORDS}")
    if not any(r["measured"] for r in complete):
        set_problems.append("no complete record includes a [measured] item; the brief requires at least one")
    print()
    print("Set: " + ("meets the brief" if not set_problems else "; ".join(set_problems)))

    if args.compile:
        REPORT_MD.parent.mkdir(parents=True, exist_ok=True)
        REPORT_MD.write_text(compile_section(records), encoding="utf-8")
        print(f"Wrote {REPORT_MD.relative_to(ROOT)}")
        if args.docx:
            sys.path.insert(0, str(Path(__file__).parent))
            from md_to_docx import build
            build(REPORT_DOCX, [REPORT_MD])
            print(f"Wrote {REPORT_DOCX.relative_to(ROOT)}")
    return 0 if not set_problems else 1


if __name__ == "__main__":
    sys.exit(main())
