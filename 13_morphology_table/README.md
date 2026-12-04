# 13 — LXX morphology table

A per-word morphology table for Rahlfs' LXX (1935), shaped like the `morphology`
table of biblemate's `data/morphology.sqlite` (which covers the Hebrew OT and
Greek NT), extended with LXX-specific columns.

Files:

- `morphology_LXX.sqlite` — the full table, SQLite database with a single
  `morphology` table of 623,693 word rows (same table name and column names
  as biblemate's `data/morphology.sqlite`)
- `morphology_LXX_revised.sqlite` — derived duplicate of the above, styled
  closer to the biblemate reference table (see "The revised table" below);
  regenerate with `build_morphology_LXX_revised.py`
- `build_morphology_LXX.py` — the generator script (re-runnable; prints a
  validation summary each run)
- `test_expand_morph.py` — standalone test of the morphology-code expander
  (asserts all 798 distinct Packard/CCAT codes in the data expand cleanly)

Quick view:

```sh
sqlite3 morphology_LXX.sqlite "SELECT * FROM morphology WHERE Book=1 AND Chapter=1 AND Verse=1;"
sqlite3 morphology_LXX_revised.sqlite "SELECT * FROM morphology WHERE Book=1 AND Chapter=1 AND Verse=1;"
```

## Book vs BookMyBible

The two book-number columns exist because the LXX data has two independent
numbering systems, and both are useful:

- **Book** (col 3) is the **12-Marvel.Bible style** book number: the number
  used in the `†b.c.v` / `‡b.c.v` verse refs of
  `12-Marvel.Bible/00-versification_original.csv`. It runs 1–39 for the OT
  (Genesis = 1, Joshua = 6, Daniel = 27 …) and 70–91 for the apocrypha
  (Baruch = 70, Sirach = 87, Tobit = 88, Odes = 91). The `†`/`‡` recension
  distinction is carried by `Source` (`main` ↔ `†`, `alternate` ↔ `‡`),
  asserted in the build.
- **BookMyBible** (col 4) keeps the **end-user deliverable numbering**
  (MyBible style, 10…800, e.g. Genesis = 10, Joshua = 60) so joins work with
  `VerseMyBible`, the tagged deliverable files
  (`11_end-users_files/MyBible/Bibles/LXX_final_*.csv`) and the per-verse
  English translations.
- Special case: the Marvel versification splits 2Esdr into Book 15 (=Ezra)
  and Book 16 (=Nehemiah), while E-verse codes it as one book — these map to
  `BookMyBible` 150/160.
- Verse labels keep their suffixes (JoshB 24:33b → Verse 33, `VerseRahlfs` =
  `24:33b`; Sus 7/8 → `VerseRahlfs` = `1:7/8`).
- `VerseRahlfs` vs `VerseMyBible`: identical apart from the prepended
  `BookMyBible` number for ~98.9% of words; the remaining ~1.1% differ
  because the deliverable BCV is integers-only — Rahlfs sub-verses
  (`24:33a`, `24:33b`, `1:1a`…`1:1s`) and verse ranges (`14:8-9`) sharing one
  integer verse all collapse into the same `VerseMyBible` (e.g. JoshB
  24:33/33a/33b → `60:24:33`). The word-level distinction survives only in
  `VerseRahlfs`.

## The revised table (`morphology_LXX_revised.sqlite`)

Derived from `morphology_LXX.sqlite` by `build_morphology_LXX_revised.py`
(the original file is left untouched). Differences:

- no `ClauseID` column (clause annotation incomplete)
- no `BookMyBible` column (the Marvel-style `Book` number is kept)
- no `LexNoNT` column (LXX↔GNT bridging stays available in the original
  table and in `09b_bridging_NT/LXXno2NTno.csv`)
- `VerseMyBible` is renamed `VerseBibleMate` and now carries
  `Book:chapter:verse` with the Marvel book number (matching the `Book`
  column), e.g. `6:24:33`; it loses the Rahlfs sub-verse suffixes just as
  `VerseMyBible` did — those survive only in `VerseRahlfs`, which sits right
  before `VerseTranslation`
- `LexicalEntry` entries are prefixed with `L` instead of `E` (also applied
  to the original file), and when there is no Strong number the entry ends
  with a single comma, e.g. `L706968,`
- `MorphologyCode` without the `lxx.` prefix, e.g. `V.AAI3S`
- `Morphology` items separated by `,` without a following space and expanded
  to full words (applied upstream in the original table too), e.g.
  `Verb,Aorist,Active,Indicative,third,Singular` — same style as biblemate's
  reference table

## Schema

The reference `morphology` column order is preserved (with `BookMyBible`
inserted); the remaining columns are LXX-specific additions.

| # | Column | Content |
|---|--------|---------|
| 1 | WordID | global word number, 1 (Gen 1:1 "ἐν") to 623,693 (last word of SusTh 64); INTEGER PRIMARY KEY |
| 2 | ClauseID | *always blank* — clause annotation (`10_clause_annotation/`) is only complete for Joel and Obadiah so far; column kept for schema parity |
| 3 | Book | **12-Marvel.Bible style book number** — the number used in the `†b.c.v` / `‡b.c.v` verse refs of `12-Marvel.Bible/00-versification_original.csv`: 1–39 for the OT (1 = Genesis, 6 = Joshua, 27 = Daniel …), 70–91 for the apocrypha (70 = Baruch, 77 = 1 Esdras, 87 = Sirach, 88 = Tobit, 91 = Odes). Alternate-recension books share numbers with their main text (JoshA and JoshB are both Book 6) — see `Source` |
| 4 | BookMyBible | the MyBible-style book number used in the end-user deliverables (`12_English_translation/books_*.csv`): 10 = Genesis … 800 = Odes; kept for joining with the deliverable tagged/translation files and `VerseMyBible` |
| 5 | Chapter | chapter per the original (Rahlfs/OSSP) versification |
| 6 | Verse | verse number per the original (Rahlfs/OSSP) versification |
| 7 | Word | accented Greek word form |
| 8 | LexicalEntry | lexeme IDs, e.g. `L704639,G1722,` — L-number = LXX lexeme ID (`02_lexemes/Lex_LXXno.csv`, 700000+ range; the numbers were formerly written with an `E` prefix); G-number = Strong's Greek (`07_StrongNumber/final_Strongs.csv`), present only when the lexeme has an NT counterpart |
| 9 | MorphologyCode | morphology tag with `lxx.` prefix, e.g. `lxx.V.AAI3S`, `lxx.N.DSF` — same tag format as in the MyBible deliverable (`11_end-users_files/MyBible/Bibles/LXX_final_main.csv`) |
| 10 | Morphology | human-readable expansion of the code, rule-based and always fully spelled out, joined with `,` (no spaces) in the style of biblemate's reference table, e.g. `V.AAI3S` → `Verb,Aorist,Active,Indicative,third,Singular`; `N.DSF` → `Noun,Dative,Singular,Feminine`; `A.APFC` → `Adjective,Accusative,Plural,Feminine,Comparative`. Person is lowercase (`first`/`second`/`third`). All 798 distinct codes in the data expand cleanly |
| 11 | Lexeme | lemma |
| 12 | Transliteration | SBL transliteration of the lemma |
| 13 | Pronunciation | modern Greek pronunciation of the lemma |
| 14 | Interlinear | *always blank* — no per-word interlinear rendering exists yet |
| 15 | Translation | *always blank* — no per-word English rendering exists yet |
| 16 | Gloss | lexeme gloss |
| 17 | BookCode | recension-level book code from E-verse, e.g. `Gen`, `JoshB`, `JoshA`, `DanTh`, `SusTh` |
| 18 | BookName | display name, e.g. `Joshua B`, `Tobit S`, `Daniel Th` |
| 19 | LexNoNT | lexeme ID of the lemma in the **Greek NT lexicon** ("E-number" space, 70001–75463, from David Troidl's `gntLookups.js`; `02_lexemes/Lex_NTno.csv`), used for LXX↔GNT lexeme bridging (`09b_bridging_NT/LXXno2NTno.csv` maps LXX E-numbers to these, e.g. 704639 → 71713 for ἐν). 547,199 words carry one (3,894 distinct GNT lexemes reached); blank for 76,494 LXX-only words (no NT counterpart) |
| 20 | Source | `main` (586,991 words, Marvel ref marker `†`) or `alternate` (36,702 words, marker `‡`) — which recension text the word belongs to (see below) |
| 21 | VerseMyBible | BCV as used in the end-user MyBible deliverable, e.g. `60:24:33` for Rahlfs JoshB 24:33b — the deliverable BCV is integers-only, so Rahlfs verse-letter suffixes collapse (see "Book vs BookMyBible" and the VerseRahlfs column) |
| 22 | VerseTranslation | English translation of the verse. Present for `main` words only — *note:* `12_English_translation/LXX_final_alternate.csv` actually contains the alternate **Greek** text, not an English translation, so alternate-recension words have no English yet |
| 23 | VerseRahlfs | exact chapter:verse label from the Marvel verse ref, keeping suffix letters and ranges, e.g. `24:33b`, `35a` (Sus 35a), `7/8` (Sus 7/8), `1:0` (verse-less rows such as Odes 1) |

## Per-word data sources

One file per column, keyed by the global word number 1..623693:

| Column | Source file |
|--------|-------------|
| Word | `01_wordlist_unicode/text_accented.csv` (3rd column) |
| Book, Chapter, Verse, VerseRahlfs | `12-Marvel.Bible/00-versification_original.csv` (`†b.c.v` refs; E-verse codes joined row-by-row) |
| LexicalEntry (L-number) | `02_lexemes/Lex_LXXno.csv` |
| LexicalEntry (G) | `07_StrongNumber/final_Strongs.csv` |
| MorphologyCode | the `<m>lxx.CODE</m>` tags of `11_end-users_files/MyBible/Bibles/LXX_final_main.csv` / `LXX_final_alternate.csv` — the **corrected** codes (user update, 2026-12-03). 144 words in 33 books differ from the older `03a_morphology_with_JTauber_patches/patched_623693.csv` (e.g. `N.GPM` → `N.GPN`, `V.AAI3P` → `V.IAI3P`, `V.PAI` → `V.PAI3S`); the patched file is superseded |
| Morphology | rule-based expansion of `MorphologyCode` (see `test_expand_morph.py`; the earlier `03b_descriptions_on_morphology_codes/code_description_623693.csv` description file used abbreviations run together with spaces, e.g. `Aor Pass Ind 3rd Plur`, and is no longer the source) |
| Lexeme | `12-Marvel.Bible/09-lexemes.csv` |
| Gloss | `12-Marvel.Bible/06-gloss.csv` |
| Transliteration | `04_SBL_transliteration/final_transliteration_SBL.csv` |
| Pronunciation | `05_pronunciation/final_pronunciation_modern_Greek.csv` |
| LexNoNT | `02_lexemes/Lex_NTno.csv` |

BookCode / BookName come from `01_wordlist_unicode/alignment_with_OSSP/E-verse.csv`
(joined to the Marvel verse refs row by row — both files have exactly 30,637
verses in the same order, one recension-level code each).

MyBible verse renumbering (`VerseMyBible`) and English translations come from
parsing both tagged deliverables:

- `11_end-users_files/MyBible/Bibles/LXX_final_main.csv` (586,991 words, main text)
- `11_end-users_files/MyBible/Bibles/LXX_final_alternate.csv` (36,702 words,
  alternate recensions) — *this file contains Greek + tags, not English*
- translations: `12_English_translation/LXX_final_main.csv` (main stream only)

Book codes and names: `12_English_translation/books_main.csv`, `books_alternate.csv`.

## The two text streams

The per-word word lists are the union of the main and alternate recension
texts; both are included, distinguished by the `Source` column
(`†` = main, `‡` = alternate in the Marvel verse refs):

| Alternate text | Book (Marvel) | BookCode | Words |
|----------------|---------------|----------|-------|
| Joshua A | 6 | JoshA | 1,064 |
| Judges A | 7 | JudgA | 15,947 |
| Tobit S | 88 | TobS | 7,233 |
| Daniel Th | 27 | DanTh | 10,453 |
| Susanna Th | 75 | SusTh | 1,134 |
| Bel Th | 73 | BelTh | 871 |

Main text (Books 6/7/27/73/75/88 = JoshB / JudgB / DanOG / BelOG / SusOG /
TobBA) keeps the `main` label.

## BCV mapping details

- `2Esdr` is coded as one E-verse book (`2Esdr`, ch 1–23), but the Marvel
  versification splits it into Book 15 (=Ezra, ch 1–10) and Book 16
  (=Nehemiah, ch 1–13); the end-user deliverables number these 150 / 160
  (`BookMyBible`).
- Merged E-verse codes were split back on the MyBible side: `1Sam/K` → 90,
  `2Sam/K` → 100, `1/3Kgs` → 110, `2/4Kgs` → 120.
- E-verse code → `books_main.csv` code differences for the main stream:
  `Dan` → DanOG (340), `Sus` → SusOG (325), `Bel` → BelOG (345).
- A few verses have no verse number in the refs (e.g. Odes, Lamentations
  proem, `†79.1.0` = EpJer): those rows get Verse = 0 and the raw label is
  visible in `VerseRahlfs` (e.g. `1:0`).
- Note markers in the deliverable verse text (e.g. `<br/><i>[a]</i>`,
  `<i>[/28]</i>`) are not words; 312 such tokens were skipped.

## Validation (printed on each build run)

- word totals: 586,991 (main) + 36,702 (alternate) = 623,693 — matches the
  per-word lists exactly
- Marvel refs and E-verse codes verified to be in row-by-row (30,637 verses)
  and per-word (623,693) agreement, with `‡` exactly matching the six
  alternate books
- 0 book-level word-count mismatches between the per-word lists and the two
  tagged deliverables
- 0 word-text mismatches
- 0 missing MyBible BCVs; 0 missing main-stream translations
- morphology codes taken from the corrected deliverable `<m>` tags (786
  distinct codes; 144 words updated vs the older patched file) and expanded
  rule-based, 0 unexpandable codes

Regenerate with:

```sh
python3 -I 13_morphology_table/build_morphology_LXX.py
```

Indexes: `(Book, Chapter, Verse)`, `(BookMyBible, VerseMyBible)`, and
`LexicalEntry` (for lexeme lookups).
