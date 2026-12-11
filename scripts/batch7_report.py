"""Batch 7 verdict assembly: manual cluster verdicts over batch6 pending
genuine rows (data/batch6_verdicts.json). Remainder stays pending_manual_read.
Writes data/batch7_verdicts.json. Promotions: 0."""
import json, os, re
from collections import Counter

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
bv = json.load(open(os.path.join(B, 'data', 'batch6_verdicts.json'), encoding='utf-8'))['rows']
pend = [r for r in bv if r.get('batch6_verdict') == 'pending_manual_read'
        and r.get('doc_verdict', '').startswith('genuine')]
print('pending genuine in:', len(pend))

def verdict(r):
    t, act, ctx = r['target_dok'], r['act'], (r.get('ctx') or '')
    if t == 'I-528':
        return 'wrong_target_parallel_act', ('I-528 suvestine/DOCX never exceeds 51 articles; cited keys '
                                             '66–80 exist in parallel ABĮ VIII-1835 (suvestine all editions)')
    if t in ('IX-1997', 'X-1809', 'XII-2732', 'X-1526'):
        if any(w in ctx for w in ('Konvencijos', 'Protokolo', 'Susitarimo', 'konvencijos')):
            return 'wrong_target_treaty_articles', 'treaty/protocol/agreement articles, not the resolved LT act'
        return 'pending_manual_read', 'treaty cluster row without treaty marker in ctx'
    if t == 'VIII-1159' and act == 'IX-2538':
        return 'wrong_target_multi_act', 'IX-2538 amends 5+ laws article-by-article; single-target resolution misroutes bare refs'
    if t == 'I-480' and all(re.match(r'^\d+\.\d+', str(k)) for k in (r['keys'] or [])):
        return 'g11_decimal_fusion', 'point+article fusion (1.68-1 = pt1 + art68-1)'
    if t == 'IX-1737':
        if act == 'X-1324':
            return 'entry_into_force_list', '„reikalavimai tampa privalomi nuo …“ final-provision enumeration'
        if act in ('X-475', 'XI-1671', 'XI-640', 'XII-741', 'XII-1392'):
            return 'wrong_target_generic_draudimo', 'citing act amends another draudimo act (VSD/IX-1904/TPVCAPD); generic-stem resolution to IX-1737'
    if t == 'VIII-667' and r['keys'] == ['45']:
        return 'wrong_target_treaty_articles', 'Schengen „bendrų sienų kontrolės panaikinimo“ 45 straipsnio — treaty ref'
    if t == 'VIII-866' and act in ('IX-923', 'IX-656') and r['keys'] != ['4']:
        return 'wrong_target_nested_abi_refs', 'refs inside amended VIII-866 art.3 text belong to ABĮ numbering, resolved by title-stem overlap'
    return 'pending_manual_read', 'carryover pending (see BATCH7 report hypotheses)'

out = []
for r in pend:
    v, reason = verdict(r)
    rec = dict(r)
    rec['batch7_verdict'] = v
    rec['batch7_reason'] = reason
    out.append(rec)

counts = Counter(r['batch7_verdict'] for r in out)
print('verdict counts:')
for k, v in counts.most_common():
    print(f'  {k}: {v}')
pend2 = [r for r in out if r['batch7_verdict'] == 'pending_manual_read']
print('still pending:', len(pend2), 'top:', Counter(r['target_dok'] for r in pend2).most_common(12))
print('still pending operative:', sum(1 for r in pend2 if r.get('operative_instruction')))
json.dump({'rows': out, 'counts': dict(counts)},
          open(os.path.join(B, 'data', 'batch7_verdicts.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('wrote data/batch7_verdicts.json; promotions: 0')
