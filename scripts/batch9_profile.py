"""Batch 9: profile pending genuine rows from batch8_verdicts by target."""
import json, os
from collections import Counter, defaultdict

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
man = {}
for l in open(os.path.join(BASE, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m

bv = json.load(open(os.path.join(BASE, 'data', 'batch8_verdicts.json'), encoding='utf-8'))['rows']
pend = [r for r in bv if r.get('batch8_verdict') == 'pending_manual_read'
        and r.get('doc_verdict', '').startswith('genuine')]
print('pending genuine:', len(pend), 'distinct targets:', len(set(r['target_dok'] for r in pend)))
by = defaultdict(list)
for r in pend:
    by[r['target_dok']].append(r)
for t, rs in sorted(by.items(), key=lambda kv: -len(kv[1])):
    if len(rs) < 3:
        continue
    print(f"\n=== {t} ({(man.get(t) or {}).get('pavadinimas', '')[:95]}) rows={len(rs)} operative={sum(1 for r in rs if r.get('operative_instruction'))}")
    print('  citing:', Counter(r['act'] for r in rs).most_common(6))
    print('  keys:', Counter((tuple(r['keys'] or []), r['part']) for r in rs).most_common(6))
    for r in rs[:4]:
        print(f"  {r['act']} a{r['from_article']} {r['keys']} p{r['part']} adopt={r.get('adopt_date')} instr={r.get('operative_instruction')} | {(r.get('ctx') or '')[:150]}")
        print(f"    title: {(man.get(r['act']) or {}).get('pavadinimas', '')[:150]}")
print('\n=== operative pending rows in targets <3 rows ===')
small = {t for t, rs in by.items() if len(rs) < 3}
for r in pend:
    if r['target_dok'] in small and r.get('operative_instruction'):
        print(f"{r['act']} a{r['from_article']} -> {r['target_dok']} {r['keys']} p{r['part']} adopt={r.get('adopt_date')} | {(r.get('ctx') or '')[:150]}")
        print(f"   title: {(man.get(r['act']) or {}).get('pavadinimas', '')[:130]}")
