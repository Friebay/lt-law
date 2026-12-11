"""Workstream B precision sample: random sample (seeded) of lemma-dead terms
with shortened-use evidence (head-lemma occurrences after definition + contexts)
for manual adjudication. Regenerate: semantic_sample.py [seed] [n]."""
import json, os, random, re, sys
from bisect import bisect_right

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

TOK_RE = re.compile(r'[A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž]+')
DEF_RE = re.compile(r'\(\s*toliau\s*[–—-]\s*([^()]{2,60})\)')

_fn = sys.argv[4] if len(sys.argv) > 4 else 'semantic_pilot3.json'
data = json.load(open(os.path.join(BASE, 'data', _fn), encoding='utf-8'))
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7
n = int(sys.argv[2]) if len(sys.argv) > 2 else 30
which = sys.argv[3] if len(sys.argv) > 3 else 'dead'
pool = data['dead_sample'] if which == 'dead' else data['dead123_sample']
# dead_sample is truncated to 80 in summary; rebuild full pools from rows if present
if 'dead_all' in data:
    pool = data['dead_all'] if which == 'dead' else data['dead123_all']
rng = random.Random(seed)
sample = rng.sample(pool, min(n, len(pool)))
print(f'pool={len(pool)} sample={len(sample)} seed={seed} which={which}')

cache = {}
def act_text(act):
    if act not in cache:
        A = json.load(open(os.path.join(CORPUS, act + '.json'), encoding='utf-8'))
        cache[act] = '\n'.join(a['norm_text'] for a in A['articles'])
    return cache[act]

for rec in sample:
    act, term = rec['act'], rec['term']
    joined = act_text(act)
    toks = list(TOK_RE.finditer(joined))
    lemmas = [lemma(m.group()) for m in toks]
    seq = [lemma(t) for t in TOK_RE.findall(term.lower())]
    m = DEF_RE.search(joined, joined.find(term) if term in joined else 0)
    # locate the specific definition marker for this term
    mend = None
    for mm in DEF_RE.finditer(joined):
        if mm.group(1).strip().strip(' ,;') == term:
            mend = mm.end()
            break
    head = seq[-1] if seq else ''
    head_after = [i for i, lm in enumerate(lemmas) if lm == head and mend is not None and toks[i].start() >= mend]
    print(f"\n{act} art? term={term!r} seq={seq} head_after={len(head_after)} hits_total={rec.get('hits_total')}")
    print('  DEFCTX:', rec.get('ctx', '')[:220])
    for i in head_after[:3]:
        s = toks[i].start()
        print('  HEADUSE:', re.sub(r'\s+', ' ', joined[max(0, s - 90):s + 110])[:220])
