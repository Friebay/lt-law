"""Workstream C deep semantic pilot, scoped to Darbo kodeksas (XII-2603).

Double-read extraction (two independent passes merged):
  pass A: "(toliau - TERM)" markers (pilot4 method);
  pass B: dash definitions "Termas - <definition>" at sentence/part starts and
          "suprantama(s) kaip" patterns (DK defines many terms this way).
Checks:
  - duplicate definitions: same normalised term, >1 definitional sentences,
    lemma-set Jaccard < 0.7 (manual-read candidates);
  - circular definitions: term -> terms mentioned in its definition -> back;
  - deadline scan: all "per N dienų/mėnesių..." period sentences (manual read
    for same-action/different-period conflicts).
Output: data/semantic_dk.json. Requires simplemma (lt), Python314 interpreter.
"""
import json, os, re
from collections import defaultdict

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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

FOLD = str.maketrans({'ą': 'a', 'ę': 'e', 'į': 'i', 'ų': 'u', 'ū': 'u',
                      'š': 's', 'ž': 'z', 'č': 'c', 'ė': 'e'})
TAIL_RE = re.compile(r'(ais|iais|oms|iems|ems|is|as|us|ys|os|es|ai|ę|ė|a|o|i|e|u|ą)$')
def key_of(lm):
    k = lm.lower().translate(FOLD)
    for _ in range(2):
        k2 = TAIL_RE.sub('', k)
        if k2 == k or len(k2) < 3:
            break
        k = k2
    return k

TOK_RE = re.compile(r'[A-Za-zĄČĘĖĖĮŠŲŪŽąčęėįšųūž]+')
def term_key(term):
    return tuple(key_of(lemma(t)) for t in TOK_RE.findall(term.lower()))

MARKER_RE = re.compile(r'\(\s*toliau\s*[–—-]\s*([^()]{2,60})\)')
DASH_RE = re.compile(r'^\s*(?:\d+(?:-\d+)?\.\s*)?([A-ZĄČĘĖĮŠŲŪŽ][^.;\n–—]{1,70}?)\s+[–—-]\s+(.{15,})')
KAIP_RE = re.compile(r'([A-ZĄČĘĖĮŠŲŪŽ][^.;\n]{2,70}?)\s+suprantama[s]?\s+kaip\s+(.{10,})')
PERIOD_RE = re.compile(r'per\s+(?:ne\s+daugiau\s+kaip\s+)?(\d+)\s+(darbo\s+)?(dienas|dienų|mėnesius|mėnesių|metus|metų|savaites|savaitių)')

def sentences(text):
    # split keeping rough sentence boundaries on '. ' followed by capital/digit
    parts = re.split(r'(?<=[\.\n])\s+(?=[A-ZĄČĘĖĮŠŲŪŽ\d])', text)
    return [p.strip() for p in parts if p.strip()]

def main():
    A = json.load(open(os.path.join(BASE, 'extracted_corpus', 'XII-2603.json'), encoding='utf-8'))
    defs = []  # {term, key, art, sentence, source}
    for a in A['articles']:
        txt = a.get('norm_text') or ''
        art = a['key']
        for m in MARKER_RE.finditer(txt):
            term = m.group(1).strip().strip(' ,;')
            if not term or len(term) > 45 or ',' in term:
                continue
            # definitional sentence = sentence containing the marker
            start = max(txt.rfind('. ', 0, m.start()), txt.rfind('.\n', 0, m.start())) + 1
            endc = [i for i in (txt.find('. ', m.end()), txt.find('.\n', m.end())) if i != -1]
            end = min(endc) + 1 if endc else len(txt)
            sent = re.sub(r'\s+', ' ', txt[start:end]).strip()
            defs.append({'term': term, 'key': term_key(term), 'art': art, 'sentence': sent, 'source': 'marker'})
        for sent in sentences(txt):
            m = DASH_RE.search(sent)
            if m:
                term = m.group(1).strip()
                # skip obvious non-definitions: long phrases with verbs at end handled manually
                if 2 <= len(term.split()) <= 7 and len(term) <= 60:
                    defs.append({'term': term, 'key': term_key(term), 'art': art,
                                 'sentence': re.sub(r'\s+', ' ', sent)[:400], 'source': 'dash'})
            m2 = KAIP_RE.search(sent)
            if m2:
                term = m2.group(1).strip()
                if 2 <= len(term.split()) <= 7 and len(term) <= 60:
                    defs.append({'term': term, 'key': term_key(term), 'art': art,
                                 'sentence': re.sub(r'\s+', ' ', sent)[:400], 'source': 'kaip'})
    # dedupe identical (key, art, sentence)
    seen = set()
    uniq = []
    for d in defs:
        k = (d['key'], d['art'], d['sentence'][:120])
        if k not in seen:
            seen.add(k)
            uniq.append(d)
    defs = uniq
    bykey = defaultdict(list)
    for d in defs:
        bykey[d['key']].append(d)
    dup_cands = []
    for key, ds in bykey.items():
        if len(ds) < 2:
            continue
        def lemset(s):
            return {key_of(lemma(t)) for t in TOK_RE.findall(s.lower())} - set(key)
        sets = [lemset(d['sentence']) for d in ds]
        minjac = 1.0
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                u = len(sets[i] | sets[j]) or 1
                minjac = min(minjac, len(sets[i] & sets[j]) / u)
        if minjac < 0.7:
            dup_cands.append({'term': ds[0]['term'], 'key': list(key), 'min_jaccard': round(minjac, 3),
                              'occurrences': [{'art': d['art'], 'source': d['source'], 'sentence': d['sentence'][:350]} for d in ds]})
    # circular definitions (2-cycles): term A's definition mentions term B and vice versa
    keyset = set(bykey.keys())
    edges = {}
    for key, ds in bykey.items():
        mentioned = set()
        for d in ds:
            skeys = [key_of(lemma(t)) for t in TOK_RE.findall(d['sentence'].lower())]
            seqs = [tuple(skeys[i:i + len(k)]) for k in keyset if k and len(k) <= 4 for i in range(len(skeys) - len(k) + 1)]
            for s in seqs:
                if s in keyset and s != key:
                    mentioned.add(s)
        edges[key] = mentioned
    cycles2 = []
    for k, ms in edges.items():
        for m in ms:
            if k in edges.get(m, set()) and str(k) < str(m):
                cycles2.append({'a': bykey[k][0]['term'], 'b': bykey[m][0]['term']})
    # deadline scan
    periods = []
    for a in A['articles']:
        txt = a.get('norm_text') or ''
        for sent in sentences(txt):
            for m in PERIOD_RE.finditer(sent):
                periods.append({'art': a['key'], 'n': int(m.group(1)),
                                'unit': ('darbo ' if m.group(2) else '') + m.group(3),
                                'sentence': re.sub(r'\s+', ' ', sent)[:350]})
    out = {'definitions_extracted': len(defs), 'distinct_terms': len(bykey),
           'duplicate_candidates': dup_cands, 'cycles2': cycles2,
           'period_sentences': periods,
           'definitions_sample': defs[:40]}
    json.dump(out, open(os.path.join(BASE, 'data', 'semantic_dk.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f"definitions={len(defs)} distinct_terms={len(bykey)} dup_cands={len(dup_cands)} cycles2={len(cycles2)} periods={len(periods)}")
    for c in dup_cands[:20]:
        print(f"\nDUP {c['term']!r} minjac={c['min_jaccard']}")
        for o in c['occurrences']:
            print(f"  art{o['art']} [{o['source']}] {o['sentence'][:230]}")
    print('\ncycles2:', cycles2[:10])
    print('\nwrote data/semantic_dk.json')

if __name__ == '__main__':
    main()
