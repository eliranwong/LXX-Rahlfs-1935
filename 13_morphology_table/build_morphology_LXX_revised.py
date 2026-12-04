#!/usr/bin/env python3
"""Derive `morphology_LXX_revised.sqlite` from `morphology_LXX.sqlite`
(the original `Morphology_LXX` table is kept untouched).

Changes applied (mirroring the biblemate reference table's style):
  - no ClauseID column (annotation incomplete)
  - no BookMyBible column (the Marvel-style Book number is kept)
  - no LexNoNT column (LXX-only words have none; bridging is available in
    the original table and 09b_bridging_NT/LXXno2NTno.csv)
  - VerseMyBible renamed VerseBibleMate, with the Marvel Book number
    (Book:chapter:verse); VerseRahlfs moved before VerseTranslation
  - LexicalEntry prefixed with `L` instead of `E` (already applied upstream)
  - when there is no Strong number, a single trailing comma instead of a double
  - MorphologyCode without the `lxx.` prefix
  - Morphology uses `,` separators without a following space
"""
import os
sqlite3 = __import__("sqlite3")

ROOT = "/home/eliran/dev/LXX-Rahlfs-1935/13_morphology_table"
SRC = f"{ROOT}/morphology_LXX.sqlite"
DST = f"{ROOT}/morphology_LXX_revised.sqlite"

SRC_COLS = ["WordID", "Book", "Chapter", "Verse", "Word", "LexicalEntry",
            "MorphologyCode", "Morphology", "Lexeme", "Transliteration",
            "Pronunciation", "Interlinear", "Translation", "Gloss", "BookCode",
            "BookName", "Source", "VerseBibleMate", "VerseRahlfs",
            "VerseTranslation"]
TYPES = {"WordID": "INTEGER PRIMARY KEY", "Book": "INTEGER",
         "Chapter": "INTEGER", "Verse": "INTEGER"}

if os.path.exists(DST):
    os.remove(DST)
con = sqlite3.connect(SRC)
con.execute("ATTACH DATABASE ? AS rev", (DST,))
con.execute("CREATE TABLE rev.morphology (" + ", ".join(
    f"{c} {TYPES.get(c, 'TEXT')}" for c in SRC_COLS) + ")")
con.execute(f"""
    INSERT INTO rev.morphology ({','.join(SRC_COLS)})
    SELECT WordID, Book, Chapter, Verse, Word,
           LexicalEntry,                       -- already L-prefixed upstream
           SUBSTR(MorphologyCode, 5),          -- drop the 'lxx.' prefix
           Morphology,                         -- biblemate-style items upstream
           Lexeme, Transliteration, Pronunciation, Interlinear, Translation,
           Gloss, BookCode, BookName, Source,
           Book || ':' || Chapter || ':' || Verse AS VerseBibleMate,
           VerseRahlfs,
           VerseTranslation
    FROM morphology
""")
for idx, sql in (
    ("idx_bcv", "CREATE INDEX rev.idx_bcv ON morphology (Book, Chapter, Verse)"),
    ("idx_lexical", "CREATE INDEX rev.idx_lexical ON morphology (LexicalEntry)"),
):
    con.execute(sql)
con.commit()
con.execute("DETACH DATABASE rev")
con.close()
print(f"written {DST}")
