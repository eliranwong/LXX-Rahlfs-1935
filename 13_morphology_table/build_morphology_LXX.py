#!/usr/bin/env python3
"""Build an LXX morphology table (.tsv) mirroring biblemate's morphology.sqlite
(schema of the Hebrew-OT / Greek-NT `morphology` table), with extra columns
for LXX-specific data.

Sources:
  01_wordlist_unicode/alignment_with_OSSP/E-verse.csv - per-word verse refs,
      original (Rahlfs) versification, both recensions
      (JoshB/JoshA, JudgB/JudgA, TobBA/TobS, Dan/DanTh, Sus/SusTh, Bel/BelTh)
  02_lexemes/Lex_LXXno.csv, Lex_NTno.csv - lexeme IDs (E-number, NT-space)
  07_StrongNumber/final_Strongs.csv      - Strong's Greek number per word
  01_wordlist_unicode/text_accented.csv  - word text
  12-Marvel.Bible/09-lexemes.csv         - lemma
  12-Marvel.Bible/06-gloss.csv           - gloss
  03a_morphology_with_JTauber_patches/patched_623693.csv - morph code
  03b_descriptions_on_morphology_codes/code_description_623693.csv
  04_SBL_transliteration/..., 05_pronunciation/...
  11_end-users_files/MyBible/Bibles/LXX_final_main.csv     (586,991 words)
  11_end-users_files/MyBible/Bibles/LXX_final_alternate.csv (36,702 words)
      deliverable BCV (verse renumbering) + per-stream English translations;
      their <m>lxx.CODE</m> tags are the CORRECTED morphology codes
      (user-corrected; supersedes 03a_morphology_with_JTauber_patches) and
      are expanded rule-based into the Morphology column
  12_English_translation/books_main.csv, books_alternate.csv - book names
"""
import csv
import re
import sys
from collections import defaultdict

ROOT = "/home/eliran/dev/LXX-Rahlfs-1935"
OUT = f"{ROOT}/13_morphology_table/morphology_LXX.sqlite"
N_WORDS = 623693

COLUMNS = ["WordID", "ClauseID", "Book", "BookMyBible", "Chapter", "Verse", "Word",
           "LexicalEntry", "MorphologyCode", "Morphology", "Lexeme",
           "Transliteration", "Pronunciation", "Interlinear", "Translation",
           "Gloss", "BookCode", "BookName", "LexNoNT", "Source",
           "VerseMyBible", "VerseTranslation", "VerseRahlfs"]


def load_per_word(path, col=1):
    vals = [None] * (N_WORDS + 1)
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            no = int(parts[0])
            vals[no] = (parts[col] if len(parts) > col else "")
    return vals


def load_verse_translation(path):
    store = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t", 3)
            if len(p) == 4 and p[0].isdigit() and p[1].isdigit() and p[2].isdigit():
                store[(int(p[0]), int(p[1]), int(p[2]))] = p[3]
    return store


def parse_tagged_bible(path, src):
    """deliverable BCV -> list of (wordtext, E, morph, strong, lexNT), file order."""
    tagged, notes = defaultdict(list), []
    with open(path, encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t", 3)
            if len(p) < 4:
                continue
            bcv = (int(p[0]), int(p[1]), int(p[2]))
            for tok in p[3].split(" "):
                if not tok:
                    continue
                tags = re.findall(r"<S>(\d+)</S>|<m>([^<]+)</m>", tok)
                text = re.sub(r"<S>\d+</S>|<m>[^<]*</m>", "", tok)
                text = re.sub(r"<[^>]*>", "", text)
                text = re.sub(r"\[[^\]]*\]", "", text).strip(" ")
                if not re.search(r"[\wÀ-￿]", text):
                    notes.append((bcv, tok))
                    continue
                vals = [a or b for a, b in tags]
                if not text or len(vals) < 2:
                    raise SystemExit(f"{src}: odd token {tok!r} in {line[:80]!r}")
                tagged[bcv].append((text, vals[0], vals[1],
                                    vals[2] if len(vals) > 2 else "",
                                    vals[3] if len(vals) > 3 else ""))
    return tagged, notes


print("loading per-word files ...")
word = load_per_word(f"{ROOT}/01_wordlist_unicode/text_accented.csv", col=2)
# 8 rows (e.g. Sir 50:27 words) lack the duplicated wordNo column: word is col 1
with open(f"{ROOT}/01_wordlist_unicode/text_accented.csv", encoding="utf-8") as _f:
    for _line in _f:
        _p = _line.rstrip("\n").split("\t")
        if len(_p) == 2 and _p[1].strip("[]0123456789./-") and not _p[1].strip().isdigit():
            word[int(_p[0])] = _p[1]
lemma = load_per_word(f"{ROOT}/12-Marvel.Bible/09-lexemes.csv")
gloss = load_per_word(f"{ROOT}/12-Marvel.Bible/06-gloss.csv")
translit = load_per_word(f"{ROOT}/04_SBL_transliteration/final_transliteration_SBL.csv")
pronun = load_per_word(f"{ROOT}/05_pronunciation/final_pronunciation_modern_Greek.csv")
strongs = load_per_word(f"{ROOT}/07_StrongNumber/final_Strongs.csv")
eLXX = load_per_word(f"{ROOT}/02_lexemes/Lex_LXXno.csv")
eNT = load_per_word(f"{ROOT}/02_lexemes/Lex_NTno.csv")
morphCode = [""] * (N_WORDS + 1)  # filled from the deliverable <m> tags below

# ---------------- morphology code -> expanded items ------------------------
# Packard/CCAT codes (POS[.suffix]) expanded to comma-separated full words,
# in the style of biblemate's reference table (e.g. Verb-Aorist-Passive-
# Indicative-third-Singular); covers all 798 distinct codes in the data.
TENSE = {'P': 'Present', 'I': 'Imperfect', 'F': 'Future', 'A': 'Aorist',
         'X': 'Perfect', 'Y': 'Pluperfect'}
VOICE = {'A': 'Active', 'M': 'Middle', 'P': 'Passive'}
MOOD = {'I': 'Indicative', 'D': 'Imperative', 'S': 'Subjunctive',
        'O': 'Optative', 'P': 'Participle', 'N': 'Infinitive'}
CASE = {'N': 'Nominative', 'D': 'Dative', 'A': 'Accusative', 'G': 'Genitive',
        'V': 'Vocative'}
NUM = {'S': 'Singular', 'P': 'Plural', 'D': 'Dual', 'X': 'unknown'}
GEN = {'M': 'Masculine', 'F': 'Feminine', 'N': 'Neuter'}
PERSON = {'1': 'first', '2': 'second', '3': 'third'}
PRON = {'RA': 'Pronoun,article', 'RD': 'Pronoun,demonstrative',
        'RI': 'Pronoun,interrogative/indefinite',
        'RP': 'Pronoun,personal/possessive', 'RR': 'Pronoun,relative',
        'RX': 'Pronoun,relative'}
COMPOUND_WORD = {'C': 'Conjunction', 'D': 'Adverb', 'P': 'Preposition',
                 'X': 'Particle', 'A': 'Adjective', 'N': 'Noun',
                 'RA': PRON['RA'], 'RD': PRON['RD'], 'RI': PRON['RI'],
                 'RP': PRON['RP'], 'RR': PRON['RR'], 'RX': PRON['RX']}
POS = {'A': 'Adjective', 'C': 'Conjunction', 'D': 'Adverb', 'I': 'Interjection',
       'M': 'Number', 'N': 'Noun', 'P': 'Preposition', 'V': 'Verb',
       'X': 'Particle', 'NS': 'Noun'}


def _pos_item(pos):
    if pos in POS:
        return POS[pos]
    if pos[:1] in POS:
        return POS[pos[:1]]
    raise ValueError(pos)


def _cg_tail(t):
    items = []
    i = 0
    if i < len(t) and t[i] in CASE:
        items.append(CASE[t[i]]); i += 1
    if i < len(t) and t[i] in NUM:
        items.append(NUM[t[i]]); i += 1
    if i < len(t) and t[i] in GEN:
        items.append(GEN[t[i]]); i += 1
    if i < len(t) and t[i] == 'C':
        items.append('Comparative'); i += 1
    if i < len(t) and t[i] == 'S':
        items.append('Superlative'); i += 1
    if i != len(t):
        raise ValueError(t)
    return items


def expand_morph(code):
    pos, _, suf = code.partition('.')
    suf = suf.replace(' ', '')
    if not suf:
        if '+' in pos:
            return [COMPOUND_WORD[p] for p in pos.split('+')]
        if pos in PRON:
            return PRON[pos].split(',')
        return [_pos_item(pos)]
    if '+' in pos:
        return [COMPOUND_WORD[p] for p in pos.split('+')] + _cg_tail(suf)
    if pos in PRON:
        return PRON[pos].split(',') + _cg_tail(suf)
    if suf == 'AAN' and pos.startswith('N'):
        return ['Noun', 'Aorist', 'Active', 'Infinitive']
    if suf == 'G/D':
        return [_pos_item(pos), 'Genitive/Dative']
    if pos.startswith('V'):
        items = [TENSE[suf[0]], VOICE[suf[1]], MOOD[suf[2]]]
        rest = suf[3:]
        if MOOD[suf[2]] == 'Participle':
            if rest and rest[0] in '123':       # aorist-passive style: person+number
                items += [PERSON[rest[0]], NUM[rest[1]]]
                if len(rest) != 2:
                    raise ValueError(code)
            else:
                items += _cg_tail(rest)
        elif rest:
            if len(rest) == 2 and rest[0] in '123':
                items += [PERSON[rest[0]], NUM[rest[1]]]
            else:
                raise ValueError(code)
        return items
    if pos[:1] == 'D' and suf == 'P':
        return ['Adverb', 'Present']
    if pos[:1] == 'A' and suf == 'P':
        return ['Adjective', 'Present']
    if pos[:1] == 'A' and suf == 'B':
        return ['Adjective']
    return [_pos_item(pos)] + _cg_tail(suf)


# ---------------- per-word BCV, Marvel.Bible style -------------
# 12-Marvel.Bible/00-versification_original.csv uses 「†b.c.v」 / 「‡b.c.v」
# refs († = main recension, ‡ = alternate recension; b = Marvel book number:
# 1-39 for the OT, 70-91 for the apocrypha), same versification as
# 01_wordlist_unicode/alignment_with_OSSP/E-verse.csv, which carries the
# recension-level book codes (JoshB, JoshA, DanTh, ...) - both files have
# 30,637 rows, one per verse, and are joined row by row.
print("loading verse refs (Marvel + E-verse) ...")
rows = []
for line in open(f"{ROOT}/12-Marvel.Bible/00-versification_original.csv",
                 encoding="utf-8"):
    p = line.rstrip("\n").split("\t")
    if len(p) >= 2 and p[1].startswith(("†", "‡")):
        rows.append((int(p[0]), p[1].strip()))
ecodes = []
for line in open(f"{ROOT}/01_wordlist_unicode/alignment_with_OSSP/E-verse.csv",
                 encoding="utf-8"):
    p = line.rstrip("\n").split("\t")
    if len(p) >= 3:
        ecodes.append((int(p[0]), p[2].strip("「」").strip()))

assert len(rows) == len(ecodes), f"row count mismatch {len(rows)} vs {len(ecodes)}"

ALT_CODES = {"JoshA", "JudgA", "TobS", "DanTh", "SusTh", "BelTh"}
CODE_BOOK = {
    "Gen": 10, "Exod": 20, "Lev": 30, "Num": 40, "Deut": 50,
    "JoshB": 60, "JoshA": 60, "JudgB": 70, "JudgA": 70, "Ruth": 80,
    "1Sam/K": 90, "2Sam/K": 100, "1/3Kgs": 110, "2/4Kgs": 120,
    "1Chr": 130, "2Chr": 140, "1Esdr": 165, "2Esdr": 150,
    "Esth": 190, "Jdt": 180, "TobBA": 170, "TobS": 170,
    "Job": 220, "Ps": 230, "PsSol": 232, "Prov": 240, "Qoh": 250,
    "Cant": 260, "Wis": 270, "Sir": 280, "Od": 800,
    "Isa": 290, "Jer": 300, "Lam": 310, "EpJer": 315, "Bar": 320,
    "Ezek": 330,
    "Dan": 340, "DanTh": 340, "Sus": 325, "SusTh": 325,
    "Bel": 345, "BelTh": 345,
    "Hos": 350, "Joel": 360, "Amos": 370, "Obad": 380, "Jonah": 390,
    "Mic": 400, "Nah": 410, "Hab": 420, "Zeph": 430, "Hag": 440,
    "Zech": 450, "Mal": 460,
    "1Mac": 462, "2Mac": 464, "3Mac": 466, "4Mac": 467,
}
# main stream: E-verse code -> code used in books_main.csv
CODE_BOOKS_MAIN = {"1Sam/K": "1Sam", "2Sam/K": "2Sam", "1/3Kgs": "1Kgs",
                   "2/4Kgs": "2Kgs", "Dan": "DanOG", "Sus": "SusOG",
                   "Bel": "BelOG", "2Esdr": "Ezra", "1Esdr": "1Esdr"}
VERSE_ONLY_CODES = {"Obad", "EpJer", "BelTh", "SusTh", "Bel", "Sus", "DanTh",
                    "PsSol", "Lam", "Od"}

bcv_word = [None] * (N_WORDS + 1)  # (code, mark, marvelBook, ch, vs, rahlfs)
code2marvel = defaultdict(set)
last_start = 0
for idx, (start, ref) in enumerate(rows):
    end = (rows[idx + 1][0] - 1) if idx + 1 < len(rows) else N_WORDS
    if start <= last_start:
        raise SystemExit(f"Marvel verse starts not strictly increasing: {start}")
    last_start = start
    estart, eref = ecodes[idx]
    assert estart == start, f"Marvel/E-verse row {idx} start mismatch {start} vs {estart}"
    code = eref.split()[0]
    m = re.match(r"([†‡])(\d+)\.(\d+)\.(.+)$", ref)
    if not m:
        raise SystemExit(f"unparseable Marvel ref: {ref!r}")
    mark, marbook, chp, label = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
    label = re.sub(r"\s+", "", label)
    m2 = re.match(r"^(\d+)", label)
    verse = int(m2.group(1)) if m2 else 0
    if code not in CODE_BOOK:
        raise SystemExit(f"unknown E-verse book code: {code!r}")
    assert (mark == "‡") == (code in ALT_CODES), \
        f"recension mismatch: {mark} {code}"
    code2marvel[(mark, marbook)].add(code)
    rahlfs = f"{chp}:{label}" if label else f"{chp}:"
    for no in range(start, end + 1):
        bcv_word[no] = (code, mark, marbook, chp, verse, rahlfs)
assert all(bcv_word[i] is not None for i in range(1, N_WORDS + 1))
# derive the deliverable (MyBible) book number for each Marvel book; 2Esdr is
# one E-verse book (ch 1-23) but Marvel books 15 (=Ezra ch 1-10) and
# 16 (=Nehemiah ch 1-13), which the end-user deliverables number 150/160.
MYB_BY_MARVEL = {}
dup = {}
for (mark, marbook), codes in code2marvel.items():
    if len(codes) != 1:
        dup[(mark, marbook)] = codes
    code = next(iter(codes))
    myb = CODE_BOOK[code]
    if (mark, marbook) == ("†", 15):
        myb = 150
    elif (mark, marbook) == ("†", 16):
        myb = 160
    MYB_BY_MARVEL[(mark, marbook)] = myb
assert not dup, f"(mark, marvel book) mapped to several codes: {dup}"

# ------------- deliverable BCV + cross-check with tagged bibles -------------
print("cross-checking with deliverable tagged bibles ...")
mainTagged, mainNotes = parse_tagged_bible(
    f"{ROOT}/11_end-users_files/MyBible/Bibles/LXX_final_main.csv", "main")
altTagged, altNotes = parse_tagged_bible(
    f"{ROOT}/11_end-users_files/MyBible/Bibles/LXX_final_alternate.csv", "alternate")
verseMain = load_verse_translation(f"{ROOT}/12_English_translation/LXX_final_main.csv")
# NOTE: 12_English_translation/LXX_final_alternate.csv is the alternate GREEK text,
# not an English translation - the alternate recensions have no English yet.

byBook = defaultdict(list)
for no in range(1, N_WORDS + 1):
    code, mark, marbook, ch, vs, rf = bcv_word[no]
    mybbook = MYB_BY_MARVEL[(mark, marbook)]
    byBook[(code, mybbook)].append(no)

myb_word = [None] * (N_WORDS + 1)  # deliverable (book, chapter, verse) per word
mism_n, mism_t = 0, 0
for (code, bookno), nos in sorted(byBook.items()):
    stream = "alt" if code in ALT_CODES else "main"
    tagged = altTagged if stream == "alt" else mainTagged
    twords, tbcvs = [], []
    for bcv in tagged:
        if bcv[0] == bookno:
            for t in tagged[bcv]:
                twords.append(t)
                tbcvs.append(bcv)
    if len(twords) != len(nos):
        mism_n += 1
        print(f"  COUNT MISMATCH {code} (book {bookno}): per-word {len(nos)} "
              f"vs tagged {len(twords)}")
        continue
    for no, t, bcv in zip(nos, twords, tbcvs):
        if word[no] != t[0]:
            mism_t += 1
            if mism_t <= 10:
                print(f"  TEXT MISMATCH word {no}: {word[no]!r} vs {t[0]!r}")
        # corrected morphology code (user update) - strip the lxx. prefix
        mcode = t[2]
        morphCode[no] = mcode[4:] if mcode.startswith("lxx.") else mcode
        myb_word[no] = bcv
print(f"  count-check: {mism_n} problem books; text mismatches: {mism_t}")
if mism_n:
    print("FATAL: book-level counts disagree", file=sys.stderr)
    sys.exit(1)

# morphology codes from the deliverables -> rule-based expansion
morphExp = [None] * (N_WORDS + 1)
_morph_lookup = {}
_failed_codes = set()
_miss_morph = 0
for _i in range(1, N_WORDS + 1):
    _c = morphCode[_i]
    if _c not in _morph_lookup:
        if not _c:
            _morph_lookup[_c] = ""
            _miss_morph += 1
        else:
            try:
                _morph_lookup[_c] = ','.join(expand_morph(_c))
            except (KeyError, ValueError, IndexError):
                _morph_lookup[_c] = ""
                _failed_codes.add(_c)
    morphExp[_i] = _morph_lookup[_c]
_n_exp = len(set(_morph_lookup) - {""})
if _failed_codes:
    print("FATAL: unexpandable morphology codes:", sorted(_failed_codes))
    sys.exit(1)
print(f"morphology: {_n_exp} distinct codes from the corrected deliverable "
      f"tags, rule-expanded to biblemate-style items; {_miss_morph} words "
      f"without a code")

# -------------------------------- book names --------------------------------
books = {}
for fn in ("books_main.csv", "books_alternate.csv"):
    for line in open(f"{ROOT}/12_English_translation/{fn}", encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 4 and p[1].isdigit():
            books[(int(p[1]), p[2])] = p[3]
            books.setdefault((int(p[1]), ""), p[3])


def book_name(bookno, code, stream):
    key = (bookno, code)
    if key in books:
        return books[key]
    # main stream: E-verse code may differ from books_main code
    code2 = CODE_BOOKS_MAIN.get(code, code)
    if code2 == "Ezra" and bookno == 160:
        code2 = "Neh"
    if key2 := books.get((bookno, code2)):
        return key2
    return books.get((bookno, ""), "")

# ------------------------------- write table --------------------------------
import sqlite3

TYPES = {"WordID": "INTEGER PRIMARY KEY", "ClauseID": "TEXT", "Book": "INTEGER",
         "BookMyBible": "INTEGER", "Chapter": "INTEGER", "Verse": "INTEGER"}
con = sqlite3.connect(OUT)
con.execute(f"DROP TABLE IF EXISTS morphology")
con.execute("CREATE TABLE morphology (" + ", ".join(
    f"{c} {TYPES.get(c, 'TEXT')}" for c in COLUMNS) + ")")
miss_vm, miss_tr = 0, 0

def rowgen():
    global miss_vm, miss_tr
    for no in range(1, N_WORDS + 1):
        code, mark, marbook, chapter, verse, rahlfs = bcv_word[no]
        mybbook = MYB_BY_MARVEL[(mark, marbook)]
        stream = "alternate" if code in ALT_CODES else "main"
        bcv = myb_word[no]
        tr = verseMain.get(bcv, "") if (bcv and stream == "main") else ""
        miss_vm += myb_word[no] is None
        if bcv and stream == "main" and not tr:
            miss_tr += 1
        lexical = f"L{eLXX[no]},{('G' + strongs[no][1:]) if strongs[no] else ''},"
        yield (
            no,          # WordID (global word number, unique)
            "",          # ClauseID (only complete for Joel/Obadiah)
            marbook,     # Book - Marvel.Bible style number (†b.c.v refs)
            mybbook,     # BookMyBible - deliverable book number (10..800)
            chapter, verse,
            word[no],
            lexical,
            f"lxx.{morphCode[no]}",
            morphExp[no],
            lemma[no],
            translit[no].replace("<br>", ""),
            pronun[no].replace("<br>", ""),
            "",          # Interlinear (no per-word rendering yet)
            "",          # Translation (no per-word translation yet)
            gloss[no].replace("<br>", " "),
            code,
            book_name(mybbook, code, stream),
            eNT[no],
            stream,
            f"{bcv[0]}:{bcv[1]}:{bcv[2]}" if bcv else "",
            tr,
            rahlfs,
        )

con.executemany(f"INSERT INTO morphology ({','.join(COLUMNS)}) "
                f"VALUES ({','.join('?' * len(COLUMNS))})", rowgen())
con.execute("CREATE INDEX idx_bcv ON morphology (Book, Chapter, Verse)")
con.execute("CREATE INDEX idx_bcvmyb ON morphology (BookMyBible, VerseMyBible)")
con.execute("CREATE INDEX idx_lexical ON morphology (LexicalEntry)")
con.commit()
con.close()
print(f"  missing deliverable BCV: {miss_vm}; missing main-stream translation: {miss_tr}")
print(f"written {OUT}")
