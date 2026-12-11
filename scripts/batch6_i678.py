"""Batch 6: I-678 cluster anatomy. I-678 title/max article; per citing act:
count, manifest title, key range, whether keys exceed I-678 max article."""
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
print('I-678:', man.get('I-678', {}).get('pavadinimas'))
cur = json.load(open(os.path.join(B, 'extracted_corpus', 'I-678.json'), encoding='utf-8'))
keys = [a['key'] for a in cur.get('articles', [])]
def base(k):
    m = re.match(r'\d+', k)
    return int(m.group()) if m else -1
print('I-678 current articles:', len(keys), 'max base:', max(base(k) for k in keys), 'sample:', keys[:8], keys[-8:])

rows = json.load(open(find('temporal_results.json'), encoding='utf-8'))['rows']
gen = [r for r in rows if r['temporal_class'].startswith('genuine') and r['target_dok'] == 'I-678']
print('I-678 genuine rows:', len(gen))
byact = defaultdict(list)
for r in gen:
    byact[r['act']].append(r)
for act, rs in sorted(byact.items(), key=lambda kv: -len(kv[1]))[:20]:
    ks = sorted({int(k) for r in rs for k in (r['keys'] or []) if str(k).isdigit()})
    print(f"\n{act} x{len(rs)} priimtas={(man.get(act) or {}).get('priimtas')}")
    print('  TITLE:', (man.get(act) or {}).get('pavadinimas', '')[:200])
    print('  keys:', ks[:30])
    print('  ctx:', (rs[0].get('ctx') or '')[:180])
over = [r for r in gen if any(str(k).isdigit() and int(k) > 58 for k in (r['keys'] or []))]
print('\nrows with any key >58:', len(over), 'citing acts:', Counter(r['act'] for r in over).most_common(10))
