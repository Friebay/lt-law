"""Semantic pilot v2: stemmed-token usage matching for defined terms.

Morphology-aware: tokenize act text, stem tokens (resolver stemmer), match term's
stem sequence. Dead = no match after definition; forward = match before definition marker.
Also reports duplicate-definition groups (snippet comparison kept from v1).
Output: data/semantic_pilot2.json.
"""
import json, os, re
from bisect import bisect_right
from collections import Counter, defaultdict

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORPUS = os.path.join(BASE, 'extracted_corpus')
_rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resolver.py')
rsrc = open(_rp, encoding='utf-8').read().rsplit("\nif __name__", 1)[0]
rns = {'__file__': _rp}; exec(rsrc, rns)
stem = rns['stem']
DEF_RE = re.compile(r'\(\s*toliau\s*[–—-]\s*([^()]{2,60})\)')
TOK_RE = re.compile(r'[A-Za-zĄČĘĖĖĮŠŲŪŽąčęėįšųūž]+')

FOLD = str.maketrans({'ą': 'a', 'ę': 'e', 'į': 'i', 'ų': 'u', 'ū': 'u', 'š': 's', 'ž': 'z', 'č': 'c'})
def fold(s):
    return s.translate(FOLD)
def term_stems(term):
    return [fold(stem(t)) for t in TOK_RE.findall(term.lower())]

def find_seq(tokens, seq):
    if not seq: return []
    out = []
    n = len(seq)
    for i in range(len(tokens) - n + 1):
        if tokens[i:i+n] == seq: out.append(i)
    return out

def main():
    dead = []; forward = []
    n_acts = n_defs = 0
    for fn in sorted(os.listdir(CORPUS)):
        if not fn.endswith('.json'): continue
        A = json.load(open(os.path.join(CORPUS, fn), encoding='utf-8'))
        if A.get('category') != 'base': continue
        n_acts += 1
        joined = '\n'.join(a['norm_text'] for a in A['articles'])
        toks = TOK_RE.findall(joined)
        stems = [fold(stem(t.lower())) for t in toks]
        tok_starts = [m.start() for m in TOK_RE.finditer(joined)]
        defs = []
        for m in DEF_RE.finditer(joined):
            term = m.group(1).strip().strip(' ,;')
            if not term or len(term) > 45 or ',' in term or ';' in term or 'toliau' in term: continue
            seq = term_stems(term)
            if not seq: continue
            defs.append((term, seq, m.start(), m.end()))
        n_defs += len(defs)
        for term, seq, mstart, mend in defs:
            hits = find_seq(stems, seq)
            def_tok = bisect_right(tok_starts, mstart) - 1
            after = [h for h in hits if tok_starts[h] >= mend]
            before = [h for h in hits if h < def_tok]
            ctx = re.sub(r'\s+', ' ', joined[max(0, mstart-120):mstart+180])[:300]
            if not after:
                dead.append({'act': fn[:-5], 'dok_nr': A.get('dok_nr'), 'term': term, 'hits_total': len(hits), 'ctx': ctx})
            if before and len(term) >= 2 and term.upper() == term:
                # abbreviation forward use (exclude hits overlapping the definition phrase itself)
                fwd = [h for h in before if not (def_tok - len(seq) - 2 <= h <= def_tok)]
                if fwd:
                    forward.append({'act': fn[:-5], 'dok_nr': A.get('dok_nr'), 'term': term, 'before_hits': len(fwd), 'ctx': ctx})
    summary = {
        'acts_scanned': n_acts, 'definitions_found': n_defs,
        'dead_definitions_stemmed': len(dead), 'forward_uses_stemmed': len(forward),
        'dead_sample': dead[:80], 'forward_sample': forward[:40],
        'dead_terms_top': Counter(d['term'] for d in dead).most_common(20),
        'dead_by_act_top': Counter(d['act'] for d in dead).most_common(12),
    }
    json.dump(summary, open(os.path.join(BASE, 'data', 'semantic_pilot2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"acts={n_acts} definitions={n_defs} dead_stemmed={len(dead)} forward_stemmed={len(forward)}")
    print('dead terms top:', summary['dead_terms_top'][:12])
    print('wrote data/semantic_pilot2.json')

if __name__ == '__main__':
    main()
