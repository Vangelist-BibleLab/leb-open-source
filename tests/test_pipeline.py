"""
Minimal smoke tests for the LEB ingestion pipeline. Run with:
    python -m pytest tests/
or, with zero dependencies:
    python tests/test_pipeline.py
"""

from __future__ import annotations

import json
import sqlite3
import sys
from contextlib import closing
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from book_meta import CANONICAL_ORDER  # noqa: E402
from build_index import build_index  # noqa: E402
from map_to_schema import build_schema, write_output  # noqa: E402
from parse_leb import parse_source_dir, parse_usfm_file, to_serializable, validate  # noqa: E402


@cache
def source_books():
    return parse_source_dir(ROOT / "data" / "source" / "usfm")


def test_all_66_books_present():
    ids = [b.book_id for b in source_books()]
    assert len(ids) == 66, f"expected 66 books, got {len(ids)}"
    assert set(ids) == set(CANONICAL_ORDER)


def test_validation_passes():
    report = validate(source_books())
    assert report["ok"], f"validation failed: {report}"
    assert report["total_verses"] == 31083


def test_known_verses_match_expected_text():
    serializable = to_serializable(source_books())
    by_id = {b["book_id"]: b for b in serializable}

    def get(book_id, chapter, verse):
        for c in by_id[book_id]["chapters"]:
            if c["chapter"] == chapter:
                for v in c["verses"]:
                    if v["verse"] == verse:
                        return v["text"]
        return None

    gen11 = get("GEN", 1, 1)
    assert gen11 is not None and "beginning" in gen11 and "God created" in gen11

    jn316 = get("JHN", 3, 16)
    assert jn316 is not None and "eternal life" in jn316

    psa231 = get("PSA", 23, 1)
    assert psa231 is not None and "shepherd" in psa231 and "not lack" in psa231

    for chapter, verse, ending in [(15, 23, "Greetings!"), (15, 29, "Farewell."), (23, 26, "Greetings!")]:
        assert get("ACT", chapter, verse).endswith(ending)

    # No stray USFM backslash markers should leak into clean text.
    for book in serializable:
        for chapter in book["chapters"]:
            for v in chapter["verses"]:
                assert "\\" not in v["text"], (
                    "stray marker in " + book["book_id"] + "." + str(chapter["chapter"]) + "." + str(v["verse"])
                )


def test_parser_keeps_empty_verses_and_note_order():
    with TemporaryDirectory() as directory:
        source = Path(directory) / "test.sfm"
        source.write_text(
            "\\id GEN\n\\c 1\n"
            "\\v 1 Sample\\ef + \\fr 1:1 \\ft First note\\ef* "
            "still here\\f + \\fr 1:1 \\ft Second note\\f*\n"
            "\\v 2\n",
            encoding="utf-8-sig",
        )
        book = parse_usfm_file(source)

    assert book is not None
    assert book.chapters[1][0].text == "Sample still here"
    assert book.chapters[1][0].footnotes == ["First note", "Second note"]
    report = validate([book, book])
    assert report["empty_verse_texts"] == ["GEN.1.2", "GEN.1.2"]
    assert report["duplicate_books"] == ["GEN"]


def test_index_build_and_search():
    with TemporaryDirectory() as directory:
        root = Path(directory)
        schema_dir = root / "schema"
        db_path = root / "leb.sqlite3"
        schema = build_schema(to_serializable(source_books()), long_form=True)
        write_output(schema, schema_dir)
        build_index(schema_dir, db_path)

        with closing(sqlite3.connect(db_path)) as conn, conn:
            assert conn.execute("SELECT count(*) FROM verses").fetchone()[0] == 31083

            rows = conn.execute(
                "SELECT v.reference FROM verses_fts f JOIN verses v ON v.rowid = f.rowid "
                "WHERE verses_fts MATCH 'shepherd' ORDER BY rank"
            ).fetchall()
            refs = [r[0] for r in rows]
            assert len(refs) >= 10
            assert "Psalms 23:1" in refs

            exact = conn.execute(
                "SELECT content FROM verses WHERE bible_id='LEB' AND id='JHN.3.16'"
            ).fetchone()
            assert exact is not None and "eternal life" in exact[0]

            token_query = "SELECT count(*) FROM verses_fts WHERE verses_fts MATCH 'updatedfixture'"
            conn.execute("UPDATE verses SET content='updatedfixture' WHERE id='JHN.3.16'")
            assert conn.execute(token_query).fetchone()[0] == 1
            conn.execute("DELETE FROM verses WHERE id='JHN.3.16'")
            assert conn.execute(token_query).fetchone()[0] == 0
            conn.execute("INSERT INTO verses_fts(verses_fts, rank) VALUES ('integrity-check', 1)")

        verse_path = schema_dir / "all_verses.json"
        verse = next(iter(schema["verses"].values()))
        verse_path.write_text(json.dumps([verse, verse]), encoding="utf-8")
        try:
            build_index(schema_dir, db_path)
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("Expected duplicate rows to fail the index build")
        with closing(sqlite3.connect(db_path)) as conn:
            assert conn.execute("SELECT count(*) FROM verses").fetchone()[0] == 31082


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    failures = 0
    for t in tests:
        try:
            t()
            print("PASS: " + t.__name__)
        except AssertionError as e:
            failures += 1
            print("FAIL: " + t.__name__ + ": " + str(e))
        except Exception as e:  # noqa: BLE001
            failures += 1
            print("ERROR: " + t.__name__ + ": " + str(e))
    if failures:
        sys.exit(1)
    print("All tests passed.")
