#!/usr/bin/env python3
"""
build_index.py — Build a local, searchable SQLite (FTS5) index of the LEB,
usable standalone by any developer with zero external dependencies, and
matching the same shape you'd use to index CSB/NIV/NKJV (or any other
API.Bible-sourced translation) for a unified full-text search experience.

Schema:
    translations(id, name, abbreviation, language, copyright, license_url)
    books(id, bible_id, name, testament, canonical_order, chapter_count)
    verses(id, bible_id, book_id, chapter, verse, reference, content,
           heading, footnotes_json)
    verses_fts (FTS5 virtual table over verses.content, verses.reference)

Usage:
    python src/build_index.py \
        --schema-dir output/leb/api_bible_schema \
        --db output/leb/leb.sqlite3

Query example (any language with an SQLite driver):
    SELECT v.reference, v.content
    FROM verses_fts f
    JOIN verses v ON v.rowid = f.rowid
    WHERE verses_fts MATCH 'shepherd'
    AND v.bible_id = 'LEB'
    ORDER BY rank;
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS translations (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    abbreviation TEXT NOT NULL,
    language TEXT NOT NULL,
    copyright TEXT NOT NULL,
    license_url TEXT
);

CREATE TABLE IF NOT EXISTS books (
    id TEXT NOT NULL,
    bible_id TEXT NOT NULL,
    name TEXT NOT NULL,
    testament TEXT NOT NULL,
    canonical_order INTEGER NOT NULL,
    chapter_count INTEGER NOT NULL,
    PRIMARY KEY (bible_id, id)
);

CREATE TABLE IF NOT EXISTS verses (
    id TEXT NOT NULL,
    bible_id TEXT NOT NULL,
    book_id TEXT NOT NULL,
    chapter INTEGER NOT NULL,
    verse INTEGER NOT NULL,
    reference TEXT NOT NULL,
    content TEXT NOT NULL,
    heading TEXT,
    footnotes_json TEXT,
    PRIMARY KEY (bible_id, id)
);

CREATE INDEX IF NOT EXISTS idx_verses_book_chapter
    ON verses (bible_id, book_id, chapter);

CREATE VIRTUAL TABLE IF NOT EXISTS verses_fts USING fts5(
    reference,
    content,
    content='verses',
    content_rowid='rowid'
);

CREATE TRIGGER IF NOT EXISTS verses_ai AFTER INSERT ON verses BEGIN
    INSERT INTO verses_fts(rowid, reference, content)
    VALUES (new.rowid, new.reference, new.content);
END;
"""


def build_index(schema_dir: Path, db_path: Path):
    bible = json.loads((schema_dir / "bible.json").read_text(encoding="utf-8"))
    books = json.loads((schema_dir / "books.json").read_text(encoding="utf-8"))
    all_verses = json.loads((schema_dir / "all_verses.json").read_text(encoding="utf-8"))

    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    conn.executescript(SCHEMA_SQL)

    conn.execute(
        "INSERT INTO translations (id, name, abbreviation, language, copyright, license_url) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            bible["id"],
            bible["name"],
            bible["abbreviation"],
            bible["language"]["id"],
            bible["copyright"],
            all_verses[0]["translation"]["licenseUrl"] if all_verses else None,
        ),
    )

    conn.executemany(
        "INSERT INTO books (id, bible_id, name, testament, canonical_order, chapter_count) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        [
            (b["id"], bible["id"], b["name"], b["testament"], b["canonicalOrder"], b["chapterCount"])
            for b in books
        ],
    )

    conn.executemany(
        "INSERT INTO verses (id, bible_id, book_id, chapter, verse, reference, content, heading, footnotes_json) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                v["id"],
                v["bibleId"],
                v["bookId"],
                int(v["chapterId"].split(".")[1]),
                int(v["id"].split(".")[-1]),
                v["reference"],
                v["content"],
                v.get("heading"),
                json.dumps(v.get("footnotes", []), ensure_ascii=False),
            )
            for v in all_verses
        ],
    )

    conn.commit()

    # Sanity check: FTS row count should match verse count.
    fts_count = conn.execute("SELECT count(*) FROM verses_fts").fetchone()[0]
    verse_count = conn.execute("SELECT count(*) FROM verses").fetchone()[0]
    conn.close()

    print(f"Built index at {db_path}")
    print(f"  translations: 1, books: {len(books)}, verses: {verse_count}, fts_rows: {fts_count}")
    if fts_count != verse_count:
        raise SystemExit("ERROR: FTS index row count does not match verse count")


def main():
    ap = argparse.ArgumentParser(description="Build a local SQLite FTS5 index of the LEB.")
    ap.add_argument("--schema-dir", default="output/leb/api_bible_schema")
    ap.add_argument("--db", default="output/leb/leb.sqlite3")
    args = ap.parse_args()
    build_index(Path(args.schema_dir), Path(args.db))


if __name__ == "__main__":
    main()
