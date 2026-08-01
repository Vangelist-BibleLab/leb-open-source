"""
Canonical book metadata for the 66-book Protestant Bible canon, used to
validate structure and map identifiers to the API.Bible-compatible schema.

Book IDs follow the USFM 3-letter standard (also used by API.Bible),
e.g. "GEN", "1CO", "REV". `expected_chapters` is the canonical chapter
count used for structural validation of the parsed source.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class BookMeta:
    usfm_id: str       # 3-letter USFM/API.Bible book id, e.g. "GEN"
    name: str           # Full English name, e.g. "Genesis"
    testament: str      # "OT" or "NT"
    order: int          # Canonical order, 1-66
    expected_chapters: int  # Canonical chapter count for validation


# (usfm_id, name, testament, expected_chapters)
_BOOKS = [
    ("GEN", "Genesis", "OT", 50),
    ("EXO", "Exodus", "OT", 40),
    ("LEV", "Leviticus", "OT", 27),
    ("NUM", "Numbers", "OT", 36),
    ("DEU", "Deuteronomy", "OT", 34),
    ("JOS", "Joshua", "OT", 24),
    ("JDG", "Judges", "OT", 21),
    ("RUT", "Ruth", "OT", 4),
    ("1SA", "1 Samuel", "OT", 31),
    ("2SA", "2 Samuel", "OT", 24),
    ("1KI", "1 Kings", "OT", 22),
    ("2KI", "2 Kings", "OT", 25),
    ("1CH", "1 Chronicles", "OT", 29),
    ("2CH", "2 Chronicles", "OT", 36),
    ("EZR", "Ezra", "OT", 10),
    ("NEH", "Nehemiah", "OT", 13),
    ("EST", "Esther", "OT", 10),
    ("JOB", "Job", "OT", 42),
    ("PSA", "Psalms", "OT", 150),
    ("PRO", "Proverbs", "OT", 31),
    ("ECC", "Ecclesiastes", "OT", 12),
    ("SNG", "Song of Songs", "OT", 8),
    ("ISA", "Isaiah", "OT", 66),
    ("JER", "Jeremiah", "OT", 52),
    ("LAM", "Lamentations", "OT", 5),
    ("EZK", "Ezekiel", "OT", 48),
    ("DAN", "Daniel", "OT", 12),
    ("HOS", "Hosea", "OT", 14),
    ("JOL", "Joel", "OT", 3),
    ("AMO", "Amos", "OT", 9),
    ("OBA", "Obadiah", "OT", 1),
    ("JON", "Jonah", "OT", 4),
    ("MIC", "Micah", "OT", 7),
    ("NAM", "Nahum", "OT", 3),
    ("HAB", "Habakkuk", "OT", 3),
    ("ZEP", "Zephaniah", "OT", 3),
    ("HAG", "Haggai", "OT", 2),
    ("ZEC", "Zechariah", "OT", 14),
    ("MAL", "Malachi", "OT", 4),
    ("MAT", "Matthew", "NT", 28),
    ("MRK", "Mark", "NT", 16),
    ("LUK", "Luke", "NT", 24),
    ("JHN", "John", "NT", 21),
    ("ACT", "Acts", "NT", 28),
    ("ROM", "Romans", "NT", 16),
    ("1CO", "1 Corinthians", "NT", 16),
    ("2CO", "2 Corinthians", "NT", 13),
    ("GAL", "Galatians", "NT", 6),
    ("EPH", "Ephesians", "NT", 6),
    ("PHP", "Philippians", "NT", 4),
    ("COL", "Colossians", "NT", 4),
    ("1TH", "1 Thessalonians", "NT", 5),
    ("2TH", "2 Thessalonians", "NT", 3),
    ("1TI", "1 Timothy", "NT", 6),
    ("2TI", "2 Timothy", "NT", 4),
    ("TIT", "Titus", "NT", 3),
    ("PHM", "Philemon", "NT", 1),
    ("HEB", "Hebrews", "NT", 13),
    ("JAS", "James", "NT", 5),
    ("1PE", "1 Peter", "NT", 5),
    ("2PE", "2 Peter", "NT", 3),
    ("1JN", "1 John", "NT", 5),
    ("2JN", "2 John", "NT", 1),
    ("3JN", "3 John", "NT", 1),
    ("JUD", "Jude", "NT", 1),
    ("REV", "Revelation", "NT", 22),
]

BOOKS: list[BookMeta] = [
    BookMeta(usfm_id=b[0], name=b[1], testament=b[2], order=i + 1, expected_chapters=b[3])
    for i, b in enumerate(_BOOKS)
]

BOOKS_BY_ID: dict[str, BookMeta] = {b.usfm_id: b for b in BOOKS}

CANONICAL_ORDER: list[str] = [b.usfm_id for b in BOOKS]

assert len(BOOKS) == 66, "Protestant canon must contain exactly 66 books"
