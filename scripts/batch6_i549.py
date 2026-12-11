"""Batch 6: I-549 cluster anatomy (73 genuine rows)."""
import json, os, re
from collections import Counter, defaultdict

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def find(rel):
    for cand in [os.path.join(B, rel), os.path.join(os.path.dirname(B), rel)]:
        if os.path.exists(cand):
            return cand
    return os.path.join(B, rel)

man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m
print('I-549:', man.get('I-549', {}).get('pavadinimas'))
cur = json.load(open(os.path.join(B, 'extracted_corpus', 'I-549.json'), encoding='utf-8'))
arts = cur.get('articles', [])
print('I-549 current articles:', len(arts), 'keys sample:', [a['key'] for a in arts[:10]])
parts_empty = sum(1 for a in arts if not a.get('parts'))
print('articles with parts=[]:', parts_empty)

rows = json.load(open(find('temporal_results.json'), encoding='utf-8'))['rows']
gen = [r for r in rows if r['temporal_class'].startswith('genuine') and r['target_dok'] == 'I-549']
print('I-549 genuine rows:', len(gen), Counter(r['temporal_class'] for r in gen))
byact = defaultdict(list)
for r in gen:
    byact[r['act']].append(r)
for act, rs in sorted(byact.items(), key=lambda kv: -len(kv[1]))[:12]:
    print(f"\n{act} x{len(rs)} priimtas={(man.get(act) or {}).get('priimtas')}")
    print('  TITLE:', (man.get(act) or {}).get('pavadinimas', '')[:180])
    print('  keys/parts:', Counter((tuple(r['keys'] or []), r['part']) for r in rs).most_common(6))
    print('  ctx:', (rs[0].get('ctx') or '')[:180])
