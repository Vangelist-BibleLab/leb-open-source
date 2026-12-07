# LEB Open Source Project

A compliant, ready-to-use pipeline that turns the **Lexham English Bible
(LEB)** into a clean, structured, API.Bible-compatible dataset — free to
drop into any Bible reading app, study tool, or scripture API, with proper
legal attribution baked in from the start.

The LEB is a modern, free-to-use English translation published by Logos
Bible Software. It's a great translation for open projects because its
license permits free commercial and non-commercial use — but that license
comes with attribution and usage-reporting obligations most projects get
wrong or skip entirely. **This project exists so you don't have to figure
that out yourself.** Parse once, get a clean dataset plus the exact
attribution snippets and rules you need, and move on to building your app.

- 66 books, 31,083 verses, fully parsed and validated
- Output matches the [API.Bible](https://docs.api.bible/) JSON schema, so it
  works as a drop-in self-hosted alternative (or companion) to translations
  you currently fetch live from API.Bible
- Local full-text search out of the box (SQLite FTS5), zero external services required
- Framework-agnostic — use the JSON/SQLite output in any language or stack
- A dedicated integration path for Supabase-backed apps (like [Lovable](https://lovable.dev) projects)
- Every legal obligation explained in plain language, with copy-pasteable attribution code

**This is not an official Logos Bible Software or Lexham Press project.**
It's an independent, open-source tool for compliantly using the LEB text
that Logos Bible Software licenses for free use.

---

## Quickstart

Requires Python 3.10+. No third-party dependencies for the core pipeline.

```bash
git clone https://github.com/<your-org>/leb-open-source.git
cd leb-open-source

# 1. Parse the LEB source (USFM) into structured JSON + a validation report
python src/parse_leb.py --source data/source/usfm \
  --out output/leb/leb_parsed.json \
  --report output/leb/validation_report.json

# 2. Map to the API.Bible-compatible schema
python src/map_to_schema.py --parsed output/leb/leb_parsed.json \
  --out-dir output/leb/api_bible_schema

# 3. Build a local full-text search index (SQLite FTS5)
python src/build_index.py --schema-dir output/leb/api_bible_schema \
  --db output/leb/leb.sqlite3

# 4. Run the test suite to confirm everything's correct
python tests/test_pipeline.py
```

That's it — you now have:
- `output/leb/api_bible_schema/` — API.Bible-shaped JSON (books, chapters, verses)
- `output/leb/leb.sqlite3` — a queryable, full-text-searchable database
- `output/leb/validation_report.json` — a structural QA report (book/chapter/verse counts, encoding checks)

The mapper includes the full attribution statement by default. The test suite
builds and checks its own temporary index, so it can also run directly after cloning.

---

## Project layout

```
leb-open-source/
├── data/source/usfm/        # Pinned LEB source text (USFM format, 66 books + front matter)
├── src/
│   ├── book_meta.py         # Canonical 66-book metadata (USFM ids, chapter counts)
│   ├── parse_leb.py         # USFM -> structured JSON, with validation
│   ├── map_to_schema.py     # Structured JSON -> API.Bible-compatible schema
│   ├── build_index.py       # API.Bible schema -> local SQLite FTS5 index
│   └── load_to_supabase.py  # Optional: load into a self-hosted Supabase/Postgres backend
├── docs/
│   ├── ATTRIBUTION.md       # Copy-pasteable attribution snippets (HTML/Markdown/React/plain text)
│   └── supabase_schema.sql  # Reference Postgres schema for self-hosted translations
├── output/leb/               # Generated: JSON, validation report, SQLite index (gitignored or committed, your call)
├── tests/test_pipeline.py    # Smoke tests: structure, known-verse accuracy, search
├── LICENSE                   # MIT license — covers the CODE only
└── LICENSE-DATA.md           # Full LEB license terms — covers the Bible TEXT/DATA
```

---

## Data source & provenance

- Translation: **Lexham English Bible (LEB)**, Version 20230701, Fourth Edition
- Copyright: © 2010, 2012 Logos Bible Software
- Source file format: USFM (Unified Standard Format Markers), the same
  format underlying most professional Bible translation and publishing
  tools
- Source repository: [BibleCorps/ENG-B-LEB2012-cc-USFM](https://github.com/BibleCorps/ENG-B-LEB2012-cc-USFM),
  pinned at commit `dbb3ba6099e7e87ebf07fc75496bb7014bc73a0b`
- Canonical LEB homepage: [lexhamenglishbible.com](https://www.lexhamenglishbible.com)

The parser validates structure automatically: all 66 canonical books
present, correct chapter counts per book, no duplicate or empty verses, no
stray markup/encoding artifacts. Run `parse_leb.py` yourself and check
`output/leb/validation_report.json` — don't take our word for it.

If you update the pinned source (a new LEB revision), update the commit
hash above and in `LICENSE-DATA.md`, and re-run the full pipeline.

---

## Schema reference

Each verse in `output/leb/api_bible_schema/all_verses.json` (and the
per-chapter files under `output/leb/api_bible_schema/books/<BOOK>/chapters/<N>/verses.json`)
looks like this, matching [API.Bible's verse content shape](https://docs.api.bible/resources/content-output-formats/):

```json
{
  "id": "JHN.3.16",
  "orgId": "JHN.3.16",
  "bibleId": "LEB",
  "bookId": "JHN",
  "chapterId": "JHN.3",
  "reference": "John 3:16",
  "content": "For in this way God loved the world, so that he gave his one and only Son, in order that everyone who believes in him will not perish, but will have eternal life.",
  "heading": "God's Love for the World",
  "footnotes": [],
  "verseCount": 1,
  "copyright": "(LEB)",
  "translation": {
    "id": "LEB",
    "name": "Lexham English Bible",
    "language": "eng",
    "licenseUrl": "https://github.com/BibleCorps/ENG-B-LEB2012-cc-USFM"
  }
}
```

| Field | Type | Notes |
|---|---|---|
| `id` / `orgId` | string | `BOOK.CHAPTER.VERSE`, e.g. `GEN.1.1` — matches API.Bible's verse ID convention |
| `bibleId` | string | Always `"LEB"` in this dataset |
| `bookId` | string | USFM 3-letter book code (`GEN`, `1CO`, `REV`, ...) |
| `chapterId` | string | `BOOK.CHAPTER`, e.g. `JHN.3` |
| `reference` | string | Human-readable reference, e.g. `"John 3:16"` |
| `content` | string | Clean verse text, footnote markers and inline formatting stripped |
| `heading` | string \| null | Section heading text immediately preceding the verse, if any |
| `footnotes` | string[] | Translator's notes for that verse (LEB includes many — literal renderings, alternate readings) |
| `copyright` | string | Attribution string — see [Attribution & licensing](#attribution--licensing) |
| `translation` | object | Metadata block identifying the source translation |

`books.json` and `books/<BOOK>/chapters.json` mirror API.Bible's `/books`
and `/books/{bookId}/chapters` endpoint shapes, so navigation code written
against API.Bible needs little to no modification to also serve LEB.

---

## Bring your own app (framework-agnostic)

The output is plain JSON and a plain SQLite file — use it from anywhere:

- **Static site / JAMstack**: read `all_verses.json` at build time, or ship
  `leb.sqlite3` and query it with [sql.js](https://sql.js.org/) in the browser.
- **Node/Python/Go/Rust backend**: load `leb.sqlite3` with any SQLite driver,
  or import the per-chapter JSON files directly.
- **Mobile app**: bundle `leb.sqlite3` as a read-only asset; every major
  mobile platform has a SQLite driver.
- **Existing API.Bible integration**: because the schema matches, you can
  route LEB requests to your local dataset while still fetching other
  translations live from API.Bible — same shape, same code path.

Example query (any SQLite client):
```sql
SELECT reference, content FROM verses
WHERE bible_id = 'LEB' AND book_id = 'PSA' AND chapter = 23;
```

Full-text search:
```sql
SELECT v.reference, v.content
FROM verses_fts f JOIN verses v ON v.rowid = f.rowid
WHERE verses_fts MATCH 'good shepherd'
ORDER BY rank
LIMIT 10;
```

---

## Lovable / Supabase integration guide

If you're building on [Lovable](https://lovable.dev) with a Supabase
backend (as this project's original author is, for a Bible reading PWA),
here's the intended path:

1. Run the core pipeline (`parse_leb.py` → `map_to_schema.py`) to generate
   `output/leb/api_bible_schema/`.
2. Apply the reference schema in [`docs/supabase_schema.sql`](docs/supabase_schema.sql)
   to your Supabase project — it defines `translations` and `verses` tables
   shaped so a self-hosted translation (LEB) and API.Bible-sourced
   translations (CSB, NIV, NKJV) can live side by side and be queried
   identically.
3. Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` as environment
   variables (never commit these).
4. Run `python src/load_to_supabase.py --schema-dir output/leb/api_bible_schema`
   to upsert the LEB into your `translations`/`verses` tables. Use
   `--dry-run` first to preview the payload without writing anything.
5. In your Lovable app, query Supabase for LEB exactly as you would for any
   other translation — `translation_id = 'LEB'` — and render the
   `copyright` field per-translation using the snippets in
   [`docs/ATTRIBUTION.md`](docs/ATTRIBUTION.md).

If your existing Bible Lab schema already uses different table or column
names, adjust the constants at the top of `load_to_supabase.py`
(`TRANSLATIONS_TABLE`, `VERSES_TABLE`) and the row-building functions —
the data shape stays the same either way.

---

## Attribution & licensing

**Two separate licenses apply to this repository:**

- **The code** (parsers, scripts, docs prose) is [MIT licensed](LICENSE) — do
  what you want with it.
- **The LEB text/data** is copyrighted by Logos Bible Software and used
  here under its free-use license — **not open source**, and it comes with
  real obligations. Read [`LICENSE-DATA.md`](LICENSE-DATA.md) in full
  before shipping this data in your own product.

Quick summary (see `LICENSE-DATA.md` for the full text):

- ✅ Free for commercial and non-commercial use
- ❌ Cannot be sold as a standalone product
- ✅ Can be sold as part of a larger work if the LEB is <25% of that work's content
- 📋 Must attribute every quotation — short form `(LEB)` for <100 verses,
  full statement (with required hyperlinks in electronic use) for 100+
  verses or app-wide use
- 📋 Annual usage reporting to Logos/Lexham Press required if you give away
  the LEB bundled with a commercial product, or sell a work with 1,000+ LEB verses

Copy-pasteable attribution snippets (plain text, Markdown, HTML, React) are
in [`docs/ATTRIBUTION.md`](docs/ATTRIBUTION.md).

**Naming note**: "Lexham" is a registered trademark. This project refers to
the translation by its common abbreviation "LEB" rather than incorporating
the "Lexham" mark into its own project name, per the license's trademark
terms — do the same if you fork this for your own product.

---

## Validation & data quality

Run the test suite to verify the pipeline end to end:

```bash
python tests/test_pipeline.py
```

This checks:
- All 66 canonical books present, correct chapter counts
- No duplicate, empty, or malformed (stray-markup) verses
- Known reference verses (Genesis 1:1, John 3:16, Psalm 23:1, ...) match expected text
- The search index builds and returns correct results

If you find a transcription issue, please open a GitHub issue with the
book/chapter/verse reference and what you expected vs. what you found.

---

## Contributing

Contributions welcome — bug fixes to the parser, additional export formats,
language bindings for the SQLite index, or documentation improvements.

1. Fork the repo and create a feature branch
2. Make your change, run `python tests/test_pipeline.py`
3. Open a pull request describing what changed and why

Please don't submit changes to the LEB text itself without a clear source
citation — this project aims to be a faithful, verifiable transcription
pipeline, not an editorial one.

## Code of conduct

Be respectful, be constructive, assume good faith. This is a project
serving a broad community of developers building very different kinds of
applications on top of the same shared text — disagreements about theology
or translation philosophy belong elsewhere; this repo is about clean data
and correct licensing.

---

## FAQ

**Why USFM as the source format instead of OSIS XML?**
USFM is the most complete, actively maintained, publicly available LEB
source we found (66/66 books, current Fourth Edition text). Older LEB OSIS/
Zefania XML mirrors exist but are outdated (2010, NT-focused, or unmaintained).
If you have access to a more current or more complete source, contributions
are welcome.

**Can I use this for a translation other than LEB?**
The pipeline is LEB-specific in its license handling and attribution
strings, but `parse_leb.py`'s USFM-parsing approach generalizes to any
USFM-formatted Bible text. Fork it and swap the source files plus the
attribution strings in `map_to_schema.py` and `LICENSE-DATA.md`.

**Does this include the Apocrypha/Deuterocanonical books?**
No — this covers the standard 66-book Protestant canon, matching the source
USFM files available for the LEB.

**Is this text guaranteed error-free?**
No. Automated structural validation catches missing/duplicate/malformed
verses, but transcription accuracy ultimately traces back to the source
USFM files. Spot-check anything mission-critical against
[lexhamenglishbible.com](https://www.lexhamenglishbible.com) or
[Biblia.com](https://biblia.com) directly.
