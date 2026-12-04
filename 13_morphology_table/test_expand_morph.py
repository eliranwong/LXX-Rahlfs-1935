import collections
import re
import sys

ROOT = "/home/eliran/dev/LXX-Rahlfs-1935"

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
COMPOUND = {'C': 'Conjunction', 'D': 'Adverb', 'P': 'Preposition',
            'X': 'Particle', 'A': 'Adjective', 'N': 'Noun',
            'RA': PRON['RA'], 'RD': PRON['RD'], 'RI': PRON['RI'],
            'RP': PRON['RP'], 'RR': PRON['RR'], 'RX': PRON['RX']}
POS = {'A': 'Adjective', 'C': 'Conjunction', 'D': 'Adverb', 'I': 'Interjection',
       'M': 'Number', 'N': 'Noun', 'P': 'Preposition', 'V': 'Verb',
       'X': 'Particle', 'NS': 'Noun'}


def cg_tail(t):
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


def expand(code):
    pos, _, suf = code.partition('.')
    suf = suf.replace(' ', '')
    if not suf:
        if '+' in pos:
            return [COMPOUND[p] for p in pos.split('+')]
        if pos in PRON:
            return PRON[pos].split(',')
        return [POS.get(pos, POS.get(pos[:1], '???'))]
    if '+' in pos:
        items = [COMPOUND[p] for p in pos.split('+')]
        return items + cg_tail(suf)
    if pos in PRON:
        return PRON[pos].split(',') + cg_tail(suf)
    if suf == 'AAN' and pos.startswith('N'):
        return ['Noun', 'Aorist', 'Active', 'Infinitive']
    if suf == 'G/D':
        return [POS.get(pos, POS.get(pos[:1], '???')), 'Genitive/Dative']
    if pos.startswith('V'):
        t, v, m = TENSE[suf[0]], VOICE[suf[1]], MOOD[suf[2]]
        rest = suf[3:]
        items = [t, v, m]
        if m == 'Participle':
            if rest and rest[0] in '123':      # aorist-passive style: person+number
                items += [PERSON[rest[0]], NUM[rest[1]]]
                if len(rest) != 2:
                    raise ValueError(code)
            else:
                items += cg_tail(rest)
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
    return [POS.get(pos[:1], '???')] + cg_tail(suf)


codes = collections.defaultdict(int)
import re as _re
for fn in ("/home/eliran/dev/LXX-Rahlfs-1935/11_end-users_files/MyBible/Bibles/"
           "LXX_final_main.csv",
           "/home/eliran/dev/LXX-Rahlfs-1935/11_end-users_files/MyBible/Bibles/"
           "LXX_final_alternate.csv"):
    for line in open(fn, encoding="utf-8"):
        for m in _re.finditer(r"<m>([^<]+)</m>", line):
            codes[m.group(1)[4:]] += 1          # strip the lxx. prefix

failed = []
out = {}
for c in sorted(codes):
    try:
        out[c] = ','.join(expand(c))
    except (KeyError, ValueError, IndexError) as e:
        failed.append((c, e))
print(f"codes: {len(codes)}, expanded: {len(out)}, failed: {len(failed)}")
for c, e in failed[:20]:
    print("  FAIL", c, e)
for c in list(out)[:14] + ['V.AAI3S', 'V.PAPNSF', 'N.DSF', 'N.G/D', 'M.ADF',
                           'RA.NSM', 'C+RP.GS', 'A.APNC', 'D.P']:
    print(f"{c:10} {out.get(c,'-')}")
