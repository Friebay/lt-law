import json, os, re, sys
from collections import Counter, defaultdict
import os
B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, B + r'\scripts')
src = open(B + r'\scripts\extract_corpus.py', encoding='utf-8').read().split("def work(")[0]
ns = {'__file__': B + r'\scripts\extract_corpus.py'}; exec(src, ns)
verds = json.load(open(B + r'\data\batch2_verdicts.json', encoding='utf-8'))['rows']
gen = [v for v in verds if v['doc_verdict'].startswith('genuine')]
man = {}
for l in open(B + r'\data\corpus_manifest.jsonl', encoding='utf-8'):
    m = json.loads(l); man[m['dok_nr']] = m

def load(act):
    p = os.path.join(B, 'extracted_corpus', act + '.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None

for dok in ('IX-743', 'XIV-598', 'I-678', 'XIV-2662', 'XIII-2077', 'XV-732'):
    rows = [r for r in gen if r['target_dok'] == dok]
    if not rows: continue
    print(f"\n===== {dok}: {len(rows)} rows | {(man.get(dok) or {}).get('pavadinimas','?')[:110]}")
    print('  keys:', Counter(tuple(r['keys']) for r in rows).most_common(8))
    print('  citing:', Counter(r['act'] for r in rows).most_common(6))
    groups = defaultdict(list)
    for r in rows: groups[(r['act'], r['from_article'], tuple(r['keys']), r.get('part'))].append(r)
    print(f'  distinct groups: {len(groups)}')
    for k, v in list(groups.items())[:10]:
        r0 = v[0]
        print(f"    x{len(v)} {k[0]} art{k[1]} {list(k[2])} part={k[3]} adopt={r0.get('adopt_date')} | {(r0.get('ctx') or '')[:145]}")
    A = load(dok)
    if A:
        arts = {a['key']: a for a in A['articles']}
        print(f"  current corpus: {len(arts)} arts suv={A.get('suvestine_from')} dotkeys={sum(1 for kk in arts if '.' in kk)}")
        for kk, c in Counter(k for r in rows for k in r['keys']).most_common(8):
            a = arts.get(kk)
            print(f"    key {kk} x{c}: " + ('ABSENT' if a is None else f"ph={a['placeholder']} parts={sorted(a['parts'].keys())[:10]} len={len(a['norm_text'])}"))
    # edition DOCX segment for first group's key
    r0 = rows[0]
    fn = f"{r0['target_did']}_{r0.get('suvestines_id')}.docx"
    path = os.path.join(B, 'batch1_docx', fn)
    if os.path.exists(path):
        paras = ns['read_paras_path'](path)
        texts = [ns['plain'](p) for p in paras]
        heads = []
        for i, p in enumerate(paras):
            kk = ns['heading_key'](p)
            if kk: heads.append((i, kk))
        for key in list(dict.fromkeys(k for r in rows[:6] for k in r['keys']))[:3]:
            hit = next(((i, kk) for i, kk in heads if kk == key), None)
            if hit:
                i, kk = hit
                seg = texts[i:i+4]
                print(f"    DOCX {key}: " + ' | '.join(s[:110] for s in seg)[:330])
            else:
                print(f"    DOCX {key}: heading NOT FOUND in edition parse ({len(heads)} headings)")
