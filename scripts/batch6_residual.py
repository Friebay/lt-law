"""Batch 6 queue computation: post-fix genuine_repealed_before_date rows not
adjudicated in batch 5 (data/batch5_verdicts.json groups)."""
import json, os
from collections import Counter

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def find(rel):
    for cand in [os.path.join(B, rel), os.path.join(os.path.dirname(B), rel)]:
        if os.path.exists(cand):
            return cand
    return os.path.join(B, rel)

rows = json.load(open(find('temporal_results.json'), encoding='utf-8'))['rows']
rep = [r for r in rows if r['temporal_class'] == 'genuine_repealed_before_date']
print('post-fix repealed rows:', len(rep))
b5 = json.load(open(os.path.join(B, 'data', 'batch5_verdicts.json'), encoding='utf-8'))['groups']
keys5 = {(g['act'], str(g['from_article']), g['target_dok'], tuple(g['keys']), g['part']) for g in b5}
resid = [r for r in rep if (r['act'], str(r['from_article']), r['target_dok'], tuple(r['keys']), r['part']) not in keys5]
print('not adjudicated in batch5:', len(resid))
c = Counter((r['act'], r['target_dok']) for r in resid)
print('residual citingxtarget groups:', len(c))
for k, v in c.most_common(30):
    print(' ', k, v)
ts = json.load(open(os.path.join(B, 'data', 'temporal_summary.json'), encoding='utf-8'))
print('counts:', ts['counts'])
print('genuine_by_target top:', list(ts['genuine_by_target'].items())[:15])
json.dump(resid, open(os.path.join(B, 'data', 'batch6_residual_rows.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('wrote data/batch6_residual_rows.json')
