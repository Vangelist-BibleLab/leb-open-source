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
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from parse_leb import parse_source_dir, validate, to_serializable  # noqa: E402
from book_meta import CANONICAL_ORDER  # noqa: E402


def test_all_66_books_present():
    books = parse_source_dir(ROOT / "data" / "source" / "usfm")
    ids = [b.book_id for b in books]
    assert len(ids) == 66, f"expected 66 books, got {len(ids)}"
    assert set(ids) == set(CANONICAL_ORDER)


def test_validation_passes():
    books = parse_source_dir(ROOT / "data" / "source" / "usfm")
    report = validate(books)
    assert report["ok"], f"validation failed: {report}"
    assert report["total_verses"] > 30000


def test_known_verses_match_expected_text():
    books = parse_source_dir(ROOT / "data" / "source" / "usfm")
    serializable = to_serializable(books)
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

    # No stray USFM backslash markers should leak into clean text.
    for book in serializable:
        for chapter in book["chapters"]:
            for v in chapter["verses"]:
                assert "\\" not in v["text"], (
                    "stray marker in " + book["book_id"] + "." + str(chapter["chapter"]) + "." + str(v["verse"])
                )


def test_index_build_and_search():
    schema_dir = ROOT / "output" / "leb" / "api_bible_schema"
    db_path = ROOT / "output" / "leb" / "leb.sqlite3"
    assert schema_dir.exists(), "run map_to_schema.py before this test"
    assert db_path.exists(), "run build_index.py before this test"

    conn = sqlite3.connect(str(db_path))
    count = conn.execute("SELECT count(*) FROM verses").fetchone()[0]
    assert count > 30000

    rows = conn.execute(
        "SELECT v.reference FROM verses_fts f JOIN verses v ON v.rowid = f.rowid "
        "WHERE verses_fts MATCH 'shepherd' ORDER BY rank"
    ).fetchall()
    refs = [r[0] for r in rows]
    assert len(refs) >= 10, "expected many shepherd-related verses"
    assert any("Psalms 23" in r for r in refs), "expected Psalm 23 somewhere in shepherd results, got " + str(refs[:10])

    exact = conn.execute(
        "SELECT content FROM verses WHERE bible_id='LEB' AND book_id='JHN' AND chapter=3 AND verse=16"
    ).fetchone()
    assert exact is not None and "eternal life" in exact[0]
    conn.close()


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
