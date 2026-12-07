#!/usr/bin/env python3
"""
parse_leb.py — Parse the Lexham English Bible (LEB) from USFM source files
into a clean, structured intermediate representation, with validation.

Source: BibleCorps/ENG-B-LEB2012-cc-USFM (USFM 3-letter book codes),
"The Lexham English Bible", Version 20230701, Fourth Edition.
Copyright 2010, 2012 Logos Bible Software. See /LICENSE-DATA.md.

Usage:
    python src/parse_leb.py \
        --source data/source/usfm \
        --out output/leb/leb_parsed.json \
        --report output/leb/validation_report.json

Parsing strategy
-----------------
USFM is a line-oriented markup format. Each physical line normally begins
with a marker (\\v, \\q1, \\p, \\s1, ...) but *inline* markers such as
\\add ... \\add*, \\f ... \\f*, \\tl ... \\tl* can appear in the middle of a
line and must NOT be treated as line/verse boundaries. This parser walks
the file line by line, tracking the "current verse" across paragraph and
poetry continuation lines (\\q1, \\q2, \\p, \\m, ...), and only strips inline
markup *after* an entire logical verse's text has been assembled. This
avoids the classic bug of naively splitting on every backslash marker,
which shreds inline formatting like \\add ... \\add*.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from book_meta import BOOKS_BY_ID, CANONICAL_ORDER  # noqa: E402


@dataclass
class Verse:
    book_id: str
    chapter: int
    verse: int
    raw: str = ""  # accumulated raw USFM text, cleaned at the end
    footnotes: list[str] = field(default_factory=list)
    heading: str | None = None
    text: str = ""


@dataclass
class ParsedBook:
    book_id: str
    name: str
    testament: str
    chapters: dict[int, list[Verse]] = field(default_factory=dict)


# A note opener must end at whitespace. Otherwise \fr inside an endnote
# can be mistaken for \f and swallow verse text up to a later \f*.
NOTE_RE = re.compile(r"\\(?P<kind>ef|f)(?=\s)(?P<body>.*?)\\(?P=kind)\*", re.DOTALL)
XREF_RE = re.compile(r"\\x(?=\s).*?\\x\*", re.DOTALL)

PAIRED_TAGS = ["add", "tl", "bk", "bd", "qs", "rq", "it", "sig", "wj", "nd", "sc", "em"]
GENERIC_TAG_RE = re.compile(r"\\[a-zA-Z0-9]+\*?")
MULTISPACE_RE = re.compile(r"[ \t]+")

# Markers that start a new logical line/unit within a verse's flow.
MARKER_LINE_RE = re.compile(r"^\\([a-zA-Z]+\d*)\s?(.*)$", re.DOTALL)

# Markers whose line content (if any) continues the current verse's text.
CONTINUATION_MARKERS = {
    "q", "q1", "q2", "q3", "q4", "p", "p1", "m", "m1", "pi", "pi1", "pi2",
    "li", "li1", "li2", "nb", "b",
}


def extract_footnotes(raw: str) -> list[str]:
    notes = []
    for match in NOTE_RE.finditer(raw):
        ft_match = re.search(r"\\ft\s+(.*)", match.group("body"), re.DOTALL)
        if ft_match:
            notes.append(clean_inline(ft_match.group(1)))
    return notes


def clean_inline(text: str) -> str:
    """Strip USFM inline markup from a text span, preserving readable words."""
    text = NOTE_RE.sub("", text)
    text = XREF_RE.sub("", text)
    for tag in PAIRED_TAGS:
        text = re.sub(rf"\\{tag}\s+", "", text)
        text = re.sub(rf"\\{tag}\*", "", text)
    text = GENERIC_TAG_RE.sub("", text)
    text = text.replace("|", "").replace("\ufeff", "")
    text = MULTISPACE_RE.sub(" ", text)
    text = unicodedata.normalize("NFC", text)
    return text.strip()


def parse_usfm_file(path: Path) -> ParsedBook | None:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if not lines:
        return None

    id_match = re.match(r"\\id\s+(\S+)", lines[0].strip())
    if not id_match:
        return None
    usfm_id = id_match.group(1).upper()
    if usfm_id == "FRT":
        return None
    if usfm_id not in BOOKS_BY_ID:
        print(f"WARNING: unknown book id '{usfm_id}' in {path.name}, skipping", file=sys.stderr)
        return None

    meta = BOOKS_BY_ID[usfm_id]
    book = ParsedBook(book_id=usfm_id, name=meta.name, testament=meta.testament)

    current_chapter = 0
    pending_heading: str | None = None
    current_verse: Verse | None = None

    def flush_verse():
        nonlocal current_verse
        if current_verse is not None:
            current_verse.footnotes = extract_footnotes(current_verse.raw)
            current_verse.text = clean_inline(current_verse.raw)
            book.chapters.setdefault(current_verse.chapter, []).append(current_verse)
        current_verse = None

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        m = MARKER_LINE_RE.match(stripped)
        if not m:
            # Continuation of the current verse's text (rare, wrapped plain text).
            if current_verse is not None:
                current_verse.raw += " " + stripped
            continue

        marker, rest = m.group(1), m.group(2)
        base_marker = re.match(r"^([a-zA-Z]+)", marker).group(1)

        if marker == "c":
            flush_verse()
            num_m = re.match(r"(\d+)", rest)
            if num_m:
                current_chapter = int(num_m.group(1))
                book.chapters.setdefault(current_chapter, [])
            continue

        if base_marker == "s":  # \s, \s1, \s2 section headings
            pending_heading = clean_inline(rest) or None
            continue

        if marker == "v":
            flush_verse()
            vm = re.match(r"(\d+)\s*(.*)", rest, re.DOTALL)
            if not vm:
                continue
            verse_num = int(vm.group(1))
            verse_body = vm.group(2)
            if current_chapter == 0:
                current_chapter = 1
                book.chapters.setdefault(current_chapter, [])
            current_verse = Verse(
                book_id=usfm_id,
                chapter=current_chapter,
                verse=verse_num,
                raw=verse_body,
                heading=pending_heading,
            )
            pending_heading = None
            continue

        if marker in CONTINUATION_MARKERS:
            if current_verse is not None and rest.strip():
                current_verse.raw += " " + rest
            continue

        # Other structural markers (\periph, \toc*, \mt*, \h, \ide, \rem, \id,
        # \cl, \d [psalm superscription], \is*, \im, \ip, \pc, \ib, \iq, \ie)
        # carry no verse content of their own and are ignored.

    flush_verse()
    return book


def parse_source_dir(source_dir: Path) -> list[ParsedBook]:
    books: list[ParsedBook] = []
    for path in sorted(source_dir.glob("*.sfm")):
        book = parse_usfm_file(path)
        if book is not None:
            books.append(book)
    order_index = {b: i for i, b in enumerate(CANONICAL_ORDER)}
    books.sort(key=lambda b: order_index.get(b.book_id, 999))
    return books


def validate(books: list[ParsedBook]) -> dict:
    report: dict = {
        "book_count": len(books),
        "expected_book_count": 66,
        "missing_books": [],
        "unexpected_books": [],
        "duplicate_books": [],
        "chapter_count_mismatches": [],
        "duplicate_verses": [],
        "empty_verse_texts": [],
        "total_verses": 0,
        "encoding_issues": [],
        "ok": True,
    }

    counts: dict[str, int] = {}
    for book in books:
        counts[book.book_id] = counts.get(book.book_id, 0) + 1
    found_ids = set(counts)
    expected_ids = set(CANONICAL_ORDER)
    report["missing_books"] = sorted(expected_ids - found_ids)
    report["unexpected_books"] = sorted(found_ids - expected_ids)
    report["duplicate_books"] = sorted(book_id for book_id, count in counts.items() if count > 1)

    for book in books:
        if book.book_id not in BOOKS_BY_ID:
            continue
        meta = BOOKS_BY_ID[book.book_id]
        actual_chapters = len(book.chapters)
        if actual_chapters != meta.expected_chapters:
            report["chapter_count_mismatches"].append({
                "book": book.book_id,
                "expected": meta.expected_chapters,
                "actual": actual_chapters,
            })

        for chapter_num, verses in book.chapters.items():
            seen_refs = set()
            for v in verses:
                ref = f"{book.book_id}.{chapter_num}.{v.verse}"
                if ref in seen_refs:
                    report["duplicate_verses"].append(ref)
                seen_refs.add(ref)
                report["total_verses"] += 1
                if not v.text.strip():
                    report["empty_verse_texts"].append(ref)
                if "\\" in v.text or "\ufffd" in v.text:
                    report["encoding_issues"].append(ref)

    report["ok"] = not any([
        report["missing_books"],
        report["unexpected_books"],
        report["duplicate_books"],
        report["chapter_count_mismatches"],
        report["duplicate_verses"],
        report["empty_verse_texts"],
        report["encoding_issues"],
    ])
    return report


def to_serializable(books: list[ParsedBook]) -> list[dict]:
    out = []
    for book in books:
        chapters_out = []
        for chapter_num in sorted(book.chapters.keys()):
            verses_out = [
                {
                    "verse": v.verse,
                    "text": v.text,
                    "footnotes": v.footnotes,
                    "heading": v.heading,
                }
                for v in sorted(book.chapters[chapter_num], key=lambda x: x.verse)
            ]
            chapters_out.append({"chapter": chapter_num, "verses": verses_out})
        out.append({
            "book_id": book.book_id,
            "name": book.name,
            "testament": book.testament,
            "chapters": chapters_out,
        })
    return out


def main():
    ap = argparse.ArgumentParser(description="Parse LEB USFM source into structured JSON.")
    ap.add_argument("--source", default="data/source/usfm", help="Directory of .sfm USFM files")
    ap.add_argument("--out", default="output/leb/leb_parsed.json", help="Output JSON path")
    ap.add_argument("--report", default="output/leb/validation_report.json", help="Validation report path")
    args = ap.parse_args()

    source_dir = Path(args.source)
    out_path = Path(args.out)
    report_path = Path(args.report)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    books = parse_source_dir(source_dir)
    report = validate(books)

    out_path.write_text(json.dumps(to_serializable(books), ensure_ascii=False, indent=2), encoding="utf-8")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Parsed {report['book_count']}/66 books, {report['total_verses']} verses.")
    print(f"Validation: {'PASS' if report['ok'] else 'ISSUES FOUND'} -- see {report_path}")
    if not report["ok"]:
        for key in ("missing_books", "unexpected_books", "duplicate_books", "chapter_count_mismatches",
                     "duplicate_verses", "empty_verse_texts", "encoding_issues"):
            if report[key]:
                print(f"  {key}: {report[key][:10]}{' ...' if len(report[key]) > 10 else ''}")
        sys.exit(1)


if __name__ == "__main__":
    main()
