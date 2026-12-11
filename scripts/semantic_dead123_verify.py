"""Hand-verification evidence printer for the 22 truly-dead (Workstream B
dead123 exhaustive adjudication, 22/28). For each (act, term): definition
marker sentences, every alias occurrence (lemma-seq / surface substring) with
position vs definition, head-token raw occurrences after definition."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORPUS = os.path.join(BASE, 'extracted_corpus')
from simplemma import lemmatize as _lem
_cache = {}
def lemma(tok):
    t = tok.lower()
    if t not in _cache:
        try:
            _cache[t] = _lem(t, lang='lt')
        except Exception:
            _cache[t] = t
    return _cache[t]

TOK_RE = re.compile(r'[A-Za-zĄČĘĖĖĮŠŲŪŽąčęėįšųūž]+')
DEF_RE = re.compile(r'\(\s*toliau\s*[–—-]\s*([^()]{2,60})\)')

CASES = [
    ('VIII-512', 'teritorinė jūra'), ('X-296', 'išlaikytinis'),
    ('XIII-2825', 'Policijos departamentas'), ('XV-393', 'leidimo turėtojas'),
    ('XIII-328', 'NACE'), ('X-1313', 'stažas'),
    ('XI-1375', 'prijungimo išlaidos'), ('IX-1597', 'Finansų įstaigų įstatymas'),
    ('I-509', 'prašymų išduoti Šengeno vizas nagrinėjimas'),
    ('XI-393', 'patronuojamoji įstaiga ES'),
    ('VIII-72', 'nelegaliai išvežti kultūros objektai'),
    ('I-1626', 'šalinimas'), ('I-1491', 'NACE'),
    ('I-1452', 'darbinis etalonas'), ('XI-2053', 'Energetikos įstatymas'),
    ('XII-2608', 'autologinis naudojimas'), ('VIII-1881', 'elektros biržos dalyvis'),
    ('VIII-500', 'Seimas'), ('VIII-2043', 'priverstinis sustojimas'),
    ('VIII-2043', 'masė be krovinio'), ('VIII-1666', 'bazinė linija'),
    ('XIV-2297', 'gyventojų pajamų mokestis'),
]

def main():
    out = []
    for act, term in CASES:
        A = json.load(open(os.path.join(CORPUS, act + '.json'), encoding='utf-8'))
        spans, parts, off = [], [], 0
        for a in A['articles']:
            spans.append((off, off + len(a['norm_text']), a['key']))
            parts.append(a['norm_text'])
            off += len(a['norm_text']) + 1
        joined = '\n'.join(parts)
        def art_of(pos):
            return next((k for s, e, k in spans if s <= pos < e), '?')
        defs = []
        for m in DEF_RE.finditer(joined):
            if m.group(1).strip().strip(' ,;') == term:
                s0 = max(joined.rfind('. ', 0, m.start()), joined.rfind('.\n', 0, m.start())) + 1
                e0c = [i for i in (joined.find('. ', m.end()), joined.find('.\n', m.end())) if i != -1]
                e0 = min(e0c) + 1 if e0c else len(joined)
                defs.append({'pos': m.start(), 'end': m.end(), 'art': art_of(m.start()),
                             'sentence': re.sub(r'\s+', ' ', joined[s0:e0]).strip()[:420]})
        seq = [lemma(t) for t in TOK_RE.findall(term.lower())]
        toks = list(TOK_RE.finditer(joined))
        lemmas = [lemma(m.group()) for m in toks]
        occ = []
        for i in range(len(lemmas) - len(seq) + 1):
            if lemmas[i:i + len(seq)] == seq:
                occ.append(toks[i].start())
        # raw substring occurrences of the term (any case form startswith stem-ish check via head token text)
        raw_hits = [m.start() for m in re.finditer(re.escape(term.split()[0][:5]), joined, re.I)] if term.split() else []
        first_end = defs[0]['end'] if defs else None
        after = [p for p in occ if first_end is not None and p >= first_end]
        rec = {'act': act, 'dok_nr': A.get('dok_nr'), 'term': term, 'definitions': defs,
               'lemma_seq_occurrences': len(occ), 'lemma_seq_after_def': len(after),
               'occ_positions': occ[:12], 'first_def_end': first_end, 'joined_len': len(joined)}
        out.append(rec)
        print(f"\n=== {act} {term!r} defs={[d['art'] for d in defs]} occ={len(occ)} after={len(after)}")
        for d in defs:
            print(f"  DEF art{d['art']}: {d['sentence'][:300]}")
        for p in occ[:8]:
            print(f"  OCC@{p} {'AFTER' if first_end is not None and p >= first_end else 'before/at'}: {re.sub(r'\\s+', ' ', joined[max(0,p-70):p+130])[:200]}")
    json.dump(out, open(os.path.join(BASE, 'data', 'semantic_dead123_verify.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('\nwrote data/semantic_dead123_verify.json')

if __name__ == '__main__':
    main()
