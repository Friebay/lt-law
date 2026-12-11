"""Batch 8 verdict assembly over regenerated batch2_verdicts (746 survivors,
post-resolver-fix pool). Carryover of batch6/7 manual verdicts by row identity;
VIII-1835 superscript-numbering artefact (new evidence); remainder pending.
Writes data/batch8_verdicts.json. Promotions: 0."""
import json, os
from collections import Counter

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
bv = json.load(open(os.path.join(BASE, 'data', 'batch2_verdicts.json'), encoding='utf-8'))['rows']

def ident(r):
    return (r.get('act'), str(r.get('from_article')), r.get('target_dok'),
            tuple(r.get('keys') or []), r.get('part'))

prior = {}
for fn, field in [('data/batch6_verdicts.json', 'batch6_verdict'), ('data/batch7_verdicts.json', 'batch7_verdict')]:
    p = os.path.join(BASE, fn)
    if not os.path.exists(p):
        continue
    rows = json.load(open(p, encoding='utf-8'))['rows']
    for r in rows:
        v = r.get(field)
        if v and v != 'pending_manual_read':
            prior[ident(r)] = (v, r.get('batch6_reason') or r.get('batch7_reason') or '')

out = []
for r in bv:
    dv = r.get('doc_verdict', '')
    rec = dict(r)
    key = ident(r)
    if dv == 'extraction_artefact_docx':
        rec['batch8_verdict'] = 'extraction_artefact_docx'
    elif dv == 'unnumbered_convention_docx':
        rec['batch8_verdict'] = 'unnumbered_convention_docx'
    elif dv.startswith('genuine'):
        if key in prior:
            rec['batch8_verdict'] = prior[key][0]
            rec['batch8_reason'] = 'carryover batch6/7: ' + (prior[key][1] or '')
        elif r.get('target_dok') == 'VIII-1835':
            rec['batch8_verdict'] = 'superscript_numbering_artefact'
            rec['batch8_reason'] = ('XI-354 (2009-07-31) inserted "26¹ straipsnis" (superscript form); '
                                    '2009 adoption DOCX raw text contains the heading — parser/suvestine '
                                    'miss superscript-numbered articles')
        else:
            rec['batch8_verdict'] = 'pending_manual_read'
    else:
        rec['batch8_verdict'] = 'pending_manual_read'
        rec['batch8_reason'] = f'doc_verdict={dv}'
    out.append(rec)

counts = Counter(r['batch8_verdict'] for r in out)
print('survivors:', len(out))
for k, v in counts.most_common():
    print(f'  {k}: {v}')
pend = [r for r in out if r['batch8_verdict'] == 'pending_manual_read' and r.get('doc_verdict', '').startswith('genuine')]
print('genuine pending:', len(pend), 'top targets:', Counter(r['target_dok'] for r in pend).most_common(12))
print('genuine pending operative:', sum(1 for r in pend if r.get('operative_instruction')))
json.dump({'rows': out, 'counts': dict(counts)},
          open(os.path.join(BASE, 'data', 'batch8_verdicts.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('wrote data/batch8_verdicts.json; promotions: 0')
