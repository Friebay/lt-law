"""Batch 7: profile pending_manual_read genuine rows from batch6_verdicts."""
import json, os, sys
from collections import Counter, defaultdict

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m

bv = json.load(open(os.path.join(B, 'data', 'batch6_verdicts.json'), encoding='utf-8'))['rows']
pend = [r for r in bv if r.get('batch6_verdict') == 'pending_manual_read'
        and r.get('doc_verdict', '').startswith('genuine')]
print('pending genuine:', len(pend))
targets = sys.argv[1:] or [t for t, _ in Counter(r['target_dok'] for r in pend).most_common(14)]
for t in targets:
    rs = [r for r in pend if r['target_dok'] == t]
    print(f"\n=== {t} ({(man.get(t) or {}).get('pavadinimas', '')[:100]}) rows={len(rs)} operative={sum(1 for r in rs if r.get('operative_instruction'))}")
    print('  citing:', Counter(r['act'] for r in rs).most_common(8))
    print('  keys:', Counter(tuple(r['keys'] or []) for r in rs).most_common(8))
    for r in rs[:4]:
        print(f"  {r['act']} a{r['from_article']} {r['keys']} p{r['part']} adopt={r.get('adopt_date')} instr={r.get('operative_instruction')} | {(r.get('ctx') or '')[:150]}")
        print(f"    title: {(man.get(r['act']) or {}).get('pavadinimas', '')[:150]}")
