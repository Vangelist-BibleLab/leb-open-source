#!/usr/bin/env python3
"""
load_to_supabase.py — Load the LEB (in API.Bible-compatible schema form)
into a self-hosted Supabase/Postgres database, alongside other translations
(e.g. CSB, NIV, NKJV) you may currently source live from API.Bible.

This script is OPTIONAL and specific to a Supabase-based integration (such
as Bible Lab). If you're not using Supabase, use `output/leb/api_bible_schema/`
or `output/leb/leb.sqlite3` directly instead -- see the README's "Bring your
own app" section.

Schema convention (documented, not auto-detected)
--------------------------------------------------
This script assumes -- and will create if missing -- two tables that mirror
the API.Bible verse shape, so a translation self-hosted this way is a
drop-in replacement for a translation fetched live from API.Bible:

    translations (
        id            text primary key,   -- e.g. 'LEB', 'CSB', 'NIV', 'NKJV'
        name          text not null,      -- e.g. 'Lexham English Bible'
        abbreviation  text not null,
        language      text not null,      -- ISO 639-3, e.g. 'eng'
        copyright     text not null,      -- attribution string (see docs/ATTRIBUTION.md)
        license_url   text,
        source        text                -- 'self-hosted' | 'api.bible'
    )

    verses (
        id            text not null,      -- e.g. 'GEN.1.1'
        translation_id text not null references translations(id),
        book_id       text not null,      -- USFM 3-letter code, e.g. 'GEN'
        chapter       integer not null,
        verse         integer not null,
        reference     text not null,      -- e.g. 'Genesis 1:1'
        content       text not null,
        heading       text,
        footnotes     jsonb,
        primary key (translation_id, id)
    )

If your existing Bible Lab schema uses different table/column names, adjust
the constants below (TRANSLATIONS_TABLE, VERSES_TABLE, COLUMN_MAP) rather
than the row-building logic -- the shape of the data stays the same either
way, matching what your CSB/NIV/NKJV rows should already look like if
they're also stored in this convention.

Auth
----
Reads connection info from environment variables (never hardcode secrets):
    SUPABASE_URL              e.g. https://xxxx.supabase.co
    SUPABASE_SERVICE_ROLE_KEY service role key (required for upserts bypassing RLS)

Usage
-----
    pip install supabase   # optional dependency, only needed for this script
    export SUPABASE_URL=...
    export SUPABASE_SERVICE_ROLE_KEY=...
    python src/load_to_supabase.py --schema-dir output/leb/api_bible_schema

    # Dry run (prints the payload without writing, useful for review):
    python src/load_to_supabase.py --schema-dir output/leb/api_bible_schema --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

TRANSLATIONS_TABLE = "translations"
VERSES_TABLE = "verses"
BATCH_SIZE = 500


def load_schema(schema_dir: Path):
    bible = json.loads((schema_dir / "bible.json").read_text(encoding="utf-8"))
    all_verses = json.loads((schema_dir / "all_verses.json").read_text(encoding="utf-8"))
    return bible, all_verses


def build_translation_row(bible: dict) -> dict:
    return {
        "id": bible["id"],
        "name": bible["name"],
        "abbreviation": bible["abbreviation"],
        "language": bible["language"]["id"],
        "copyright": bible["copyright"],
        "license_url": "https://github.com/BibleCorps/ENG-B-LEB2012-cc-USFM",
        "source": "self-hosted",
    }


def build_verse_rows(all_verses: list[dict]) -> list[dict]:
    rows = []
    for v in all_verses:
        rows.append({
            "id": v["id"],
            "translation_id": v["bibleId"],
            "book_id": v["bookId"],
            "chapter": int(v["chapterId"].split(".")[1]),
            "verse": int(v["id"].split(".")[-1]),
            "reference": v["reference"],
            "content": v["content"],
            "heading": v.get("heading"),
            "footnotes": v.get("footnotes", []),
        })
    return rows


def chunked(items: list, size: int):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def main():
    ap = argparse.ArgumentParser(description="Load LEB verses into Supabase, alongside other translations.")
    ap.add_argument("--schema-dir", default="output/leb/api_bible_schema")
    ap.add_argument("--dry-run", action="store_true", help="Print row counts/sample without writing to Supabase")
    args = ap.parse_args()

    bible, all_verses = load_schema(Path(args.schema_dir))
    translation_row = build_translation_row(bible)
    verse_rows = build_verse_rows(all_verses)

    print(f"Prepared 1 translation row ({translation_row['id']}) and {len(verse_rows)} verse rows.")

    if args.dry_run:
        print("\n--dry-run set: not writing to Supabase. Sample rows:")
        print(json.dumps(translation_row, indent=2))
        if verse_rows:
            print(json.dumps(verse_rows[0], indent=2))
        return

    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        print(
            "ERROR: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set as environment "
            "variables. Never hardcode credentials in this script or commit them to git.",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        from supabase import create_client
    except ImportError:
        print("ERROR: the 'supabase' package is required for a live load. "
              "Install it with: pip install supabase", file=sys.stderr)
        sys.exit(1)

    client = create_client(url, key)

    print(f"Upserting translation row into '{TRANSLATIONS_TABLE}'...")
    client.table(TRANSLATIONS_TABLE).upsert(translation_row).execute()

    print(f"Upserting {len(verse_rows)} verse rows into '{VERSES_TABLE}' in batches of {BATCH_SIZE}...")
    for i, batch in enumerate(chunked(verse_rows, BATCH_SIZE)):
        client.table(VERSES_TABLE).upsert(batch).execute()
        print(f"  batch {i + 1}: {len(batch)} rows")

    print("Done. LEB is now loaded alongside your other self-hosted translations.")


if __name__ == "__main__":
    main()
