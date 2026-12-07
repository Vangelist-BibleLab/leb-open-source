#!/usr/bin/env python3
"""
map_to_schema.py — Map parsed LEB verses onto an API.Bible-compatible JSON
schema, so the output can be dropped into apps built against API.Bible
(scripture.api.bible) with minimal or no glue code, and remains generically
useful for any Bible app.

Output shape (per verse), matching API.Bible's `/verses/{verseId}` response:

{
  "id": "GEN.1.1",
  "orgId": "GEN.1.1",
  "bibleId": "LEB",
  "bookId": "GEN",
  "chapterId": "GEN.1",
  "reference": "Gen 1:1",
  "content": "In the beginning, God created the heavens and the earth\u2014",
  "verseCount": 1,
  "copyright": "<short attribution string, see LICENSE-DATA.md>",
  "translation": {
    "id": "LEB",
    "name": "Lexham English Bible",
    "language": "eng",
    "licenseUrl": "https://github.com/BibleCorps/ENG-B-LEB2012-cc-USFM"
  }
}

Also emits book- and chapter-level index files (`books.json`,
`<BOOK>/chapters.json`) mirroring API.Bible's `/books` and
`/books/{bookId}/chapters` endpoints, so navigation code that expects
those shapes works unmodified.

Usage:
    python src/map_to_schema.py \
        --parsed output/leb/leb_parsed.json \
        --out-dir output/leb/api_bible_schema
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from book_meta import BOOKS_BY_ID  # noqa: E402

BIBLE_ID = "LEB"
TRANSLATION_NAME = "Lexham English Bible"
LANGUAGE_CODE = "eng"

# Short-form attribution: required whenever fewer than 100 verses of the LEB
# are quoted in a single work (per LICENSE-DATA.md). Long-form is required
# for 100+ verses or any electronic/bundled use — see docs/ATTRIBUTION.md
# and the README for full text and required hyperlinks.
SHORT_COPYRIGHT = "(LEB)"
LONG_COPYRIGHT = (
    "Scripture quotations marked (LEB) are from the Lexham English Bible. "
    "Copyright 2012 Logos Bible Software. Lexham is a registered trademark "
    "of Logos Bible Software."
)


def reference_string(book_name: str, chapter: int, verse: int) -> str:
    return f"{book_name} {chapter}:{verse}"


def build_schema(parsed: list[dict], long_form: bool) -> dict:
    copyright_str = LONG_COPYRIGHT if long_form else SHORT_COPYRIGHT

    books_index = []
    verses_out: dict[str, dict] = {}
    chapters_index: dict[str, list[dict]] = {}

    for book in parsed:
        book_id = book["book_id"]
        meta = BOOKS_BY_ID[book_id]
        books_index.append({
            "id": book_id,
            "bibleId": BIBLE_ID,
            "name": meta.name,
            "nameLong": meta.name,
            "testament": meta.testament,
            "canonicalOrder": meta.order,
            "chapterCount": len(book["chapters"]),
        })

        chapter_entries = []
        for chapter in book["chapters"]:
            chapter_num = chapter["chapter"]
            chapter_id = f"{book_id}.{chapter_num}"
            verse_ids = []

            for v in chapter["verses"]:
                verse_id = f"{book_id}.{chapter_num}.{v['verse']}"
                if verse_id in verses_out:
                    raise ValueError(f"Duplicate verse in parsed input: {verse_id}")
                verse_ids.append(verse_id)
                verses_out[verse_id] = {
                    "id": verse_id,
                    "orgId": verse_id,
                    "bibleId": BIBLE_ID,
                    "bookId": book_id,
                    "chapterId": chapter_id,
                    "reference": reference_string(meta.name, chapter_num, v["verse"]),
                    "content": v["text"],
                    "heading": v["heading"],
                    "footnotes": v["footnotes"],
                    "verseCount": 1,
                    "copyright": copyright_str,
                    "translation": {
                        "id": BIBLE_ID,
                        "name": TRANSLATION_NAME,
                        "language": LANGUAGE_CODE,
                        "licenseUrl": "https://github.com/BibleCorps/ENG-B-LEB2012-cc-USFM",
                    },
                }

            chapter_entries.append({
                "id": chapter_id,
                "bibleId": BIBLE_ID,
                "bookId": book_id,
                "number": str(chapter_num),
                "reference": f"{meta.name} {chapter_num}",
                "verseCount": len(verse_ids),
                "copyright": copyright_str,
            })

        chapters_index[book_id] = chapter_entries

    return {
        "bible": {
            "id": BIBLE_ID,
            "name": TRANSLATION_NAME,
            "abbreviation": "LEB",
            "language": {"id": LANGUAGE_CODE, "name": "English"},
            "copyright": copyright_str,
            "description": (
                "The Lexham English Bible (LEB), Version 20230701, Fourth Edition. "
                "Copyright 2010, 2012 Logos Bible Software. Free to use under the "
                "terms in LICENSE-DATA.md; not sellable as a standalone work."
            ),
        },
        "books": books_index,
        "chapters": chapters_index,
        "verses": verses_out,
    }


def write_output(schema: dict, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "bible.json").write_text(
        json.dumps(schema["bible"], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "books.json").write_text(
        json.dumps(schema["books"], ensure_ascii=False, indent=2), encoding="utf-8"
    )

    for book_id, chapters in schema["chapters"].items():
        book_dir = out_dir / "books" / book_id
        book_dir.mkdir(parents=True, exist_ok=True)
        (book_dir / "chapters.json").write_text(
            json.dumps(chapters, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # Group verses by book/chapter for per-chapter files (matches API.Bible's
    # per-chapter verse content granularity), plus one combined file for
    # convenience (full-Bible search/index building).
    by_book_chapter: dict[str, dict[str, dict]] = {}
    for verse_id, verse in schema["verses"].items():
        book_id = verse["bookId"]
        chapter_id = verse["chapterId"]
        by_book_chapter.setdefault(book_id, {}).setdefault(chapter_id, {})[verse_id] = verse

    for book_id, chapters in by_book_chapter.items():
        for chapter_id, verses in chapters.items():
            chapter_num = chapter_id.split(".")[1]
            verse_dir = out_dir / "books" / book_id / "chapters" / chapter_num
            verse_dir.mkdir(parents=True, exist_ok=True)
            ordered = sorted(verses.values(), key=lambda v: int(v["id"].split(".")[-1]))
            (verse_dir / "verses.json").write_text(
                json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8"
            )

    all_verses_sorted = sorted(
        schema["verses"].values(),
        key=lambda v: (v["bookId"], int(v["chapterId"].split(".")[1]), int(v["id"].split(".")[-1])),
    )
    (out_dir / "all_verses.json").write_text(
        json.dumps(all_verses_sorted, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def main():
    ap = argparse.ArgumentParser(description="Map parsed LEB JSON to API.Bible-compatible schema.")
    ap.add_argument("--parsed", default="output/leb/leb_parsed.json")
    ap.add_argument("--out-dir", default="output/leb/api_bible_schema")
    attribution = ap.add_mutually_exclusive_group()
    attribution.add_argument(
        "--long-form-copyright",
        dest="long_form_copyright",
        action="store_true",
        help="Use the full LEB copyright statement (default).",
    )
    attribution.add_argument(
        "--short-form-copyright",
        dest="long_form_copyright",
        action="store_false",
        help="Use the short '(LEB)' tag for eligible excerpts. See docs/ATTRIBUTION.md.",
    )
    ap.set_defaults(long_form_copyright=True)
    args = ap.parse_args()

    parsed = json.loads(Path(args.parsed).read_text(encoding="utf-8"))
    schema = build_schema(parsed, long_form=args.long_form_copyright)
    write_output(schema, Path(args.out_dir))

    print(f"Wrote API.Bible-compatible schema for {len(schema['books'])} books, "
          f"{len(schema['verses'])} verses to {args.out_dir}")


if __name__ == "__main__":
    main()
