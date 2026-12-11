"""Batch 6: anatomy of fresh triage survivors (data/batch2_triage.json)."""
import json, os
from collections import Counter

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tri = json.load(open(os.path.join(B, 'data', 'batch2_triage.json'), encoding='utf-8'))['rows']
surv = [r for r in tri if r['triage'].startswith('survivor')]
print('survivors:', len(surv))
print('same_law_created:', Counter(bool(r.get('same_law_created')) for r in surv))
print('operative_instruction:', Counter(bool(r.get('operative_instruction')) for r in surv))
hyph = [r for r in surv if any('-' in str(k) for k in (r['keys'] or []))]
print('hyphenated-key survivors:', len(hyph), 'same_law among them:', Counter(bool(r.get('same_law_created')) for r in hyph))
print('top targets (survivors):')
for k, v in Counter(r['target_dok'] for r in surv).most_common(20):
    print(' ', k, v, 'same_law:', sum(1 for r in surv if r['target_dok'] == k and r.get('same_law_created')))
print('top targets (survivors, not same_law_created):')
for k, v in Counter(r['target_dok'] for r in surv if not r.get('same_law_created')).most_common(20):
    print(' ', k, v)
