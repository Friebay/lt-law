"""Batch 7 checks: VIII-1316 verify edition choice vs adopt_date; I-480 key4 ctx."""
import json, os

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
bv = json.load(open(os.path.join(B, 'data', 'batch6_verdicts.json'), encoding='utf-8'))['rows']
pend = [r for r in bv if r.get('batch6_verdict') == 'pending_manual_read']
print('VIII-1316 pending rows:')
for r in pend:
    if r['target_dok'] == 'VIII-1316':
        print(f"  {r['act']} adopt={r.get('adopt_date')} keys={r['keys']} p{r['part']} suvid={r.get('suvestines_id')} doc={r.get('doc_verdict')}")
print('\nI-480 key4 pending rows:')
for r in pend:
    if r['target_dok'] == 'I-480' and r['keys'] == ['4']:
        print(f"  {r['act']} a{r['from_article']} p{r['part']} adopt={r.get('adopt_date')} | {(r.get('ctx') or '')[:220]}")
print('\nXII-1869 in batch6 verdicts (all):')
from collections import Counter
c = Counter(r.get('batch6_verdict') for r in bv if r['target_dok'] == 'XII-1869')
print(' ', dict(c))
