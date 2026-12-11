"""Batch 5 verdict assembly: assign a verdict to every Q1 group from
data/batch5_groups.json (pre-fix snapshot) using, in precedence order:
promoted-excluded, batch-1 already-adjudicated, DOCX checks
(data/batch5_docx_checks.json), explicit manual maps (entry lists read in
full citing text, bibliography enumerations, XIV-3033 self-ref, renumbering),
ctx classes, same-law flag, spent (adoption < repeal). Asserts completeness.
Writes data/batch5_verdicts.json (+ I-2882 probe section)."""
import json, os
from collections import Counter

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
gs = json.load(open(os.path.join(B, 'data', 'batch5_groups.json'), encoding='utf-8'))
docx = json.load(open(os.path.join(B, 'data', 'batch5_docx_checks.json'), encoding='utf-8'))
docx_live = {(d['act'], d['target_dok'], tuple(d['keys']), d['part']) for d in docx
             if d.get('docx') and all(not v.get('absent') and not v.get('placeholder')
                                     and (d['part'] is None or d['part'] in v.get('parts', [])
                                          or d['part'].split('-')[0] in v.get('parts', []))
                                     for v in d['docx'].values())}

def K(g):
    return (g['act'], g['from_article'], g['target_dok'], tuple(g['keys']), g.get('part'))

PROMOTED = {
    ('XII-1818', 'IX-994', ('149', '150'), None): 'LT-010',
    ('XIV-635', 'IX-2135', ('63',), '3'): 'LT-011',
    ('XIV-2406', 'VIII-450', ('11',), None): 'LT-012',
}
# batch-1 adjudicated groups (docs/BATCH1_REPORT.md) -> batch-1 reason
BATCH1 = {
    ('XIII-101', 'VIII-1682', ('29',), '3'): 'same_law_restoration',
    ('XIII-268', 'IX-2152', ('4',), '1'): 'unnumbered_convention',
    ('XII-2488', 'IX-2152', ('4',), '1'): 'unnumbered_convention',
    ('XIV-2783', 'XI-329', ('23',), '1'): 'unnumbered_convention',
    ('XV-663', 'VIII-2032', ('4',), '8'): 'future_effect_restoration',
    ('XV-155', 'IX-751', ('122',), '3'): 'occurrence_theorem_only_LT007',
    ('XIV-1732', 'VIII-450', ('11',), None): 'same_law_repealer_transitional',
    ('XV-348', 'IX-1691', ('6',), '6'): 'same_law_repealer_transitional',
    ('XIII-1858', 'IX-2152', ('8',), None): 'entry_into_force_list',
    ('XII-2427', 'I-1340', ('2',), '23'): 'renumbering_instruction',
    ('XII-2427', 'I-1340', ('2',), '24'): 'renumbering_instruction',
    ('XI-1480', 'IX-743', ('169',), '2'): 'spent_instruction',
    ('XI-1480', 'IX-743', ('170',), '3'): 'spent_instruction',
    ('XI-1480', 'IX-743', ('563',), '3'): 'spent_instruction',
    ('XI-1480', 'IX-743', ('564',), '1'): 'spent_instruction',
    ('XIV-785', 'XII-1869', ('591',), None): 'spent_instruction',
}
ENTRY_MANUAL = {
    ('XIII-2254', 'IX-2152'), ('XIII-2338', 'IX-2206'), ('XIII-2869', 'XI-1375'),
    ('XIII-3390', 'IX-2206'), ('XIV-1258', 'XI-242'), ('XIV-2312', 'VIII-2032'),
    ('XIV-2784', 'IX-2206'), ('XIV-2935', 'VIII-2032'), ('XV-33', 'VIII-2032'),
    ('XV-634', 'VIII-2032'), ('XIV-1262', 'XI-242'), ('XV-512', 'VIII-1881'),
    ('VIII-1927', 'VIII-1030'),
}
BIBLIO = {('IX-2085', 'I-678'), ('X-1685', 'I-480')}

out = []
for g in gs:
    act, fa, target, keys, part = K(g)
    rec = dict(g)
    pk = (act, target, keys, part)
    if pk in PROMOTED:
        rec['verdict'] = 'excluded_already_promoted'
        rec['reason'] = PROMOTED[pk]
    elif pk in BATCH1:
        rec['verdict'] = BATCH1[pk]
        rec['batch1_adjudicated'] = True
    elif (act, fa, target, keys, part) and (act, target, keys, part) in docx_live:
        if (act, target) == ('XII-2489', 'VIII-723'):
            rec['verdict'] = 'transitional_application'
            rec['reason'] = ('art64 part1 text in adoption DOCX is "Neteko galios nuo '
                             '2015-04-21"; citing sentence is a transitional cohort clause')
        else:
            rec['verdict'] = 'extraction_artefact_present_in_docx'
    elif (act, target) in ENTRY_MANUAL:
        rec['verdict'] = 'entry_into_force_list'
    elif (act, target) in BIBLIO:
        rec['verdict'] = 'bibliography_title_internal'
    elif (act, target) == ('XIV-3033', 'VIII-1968'):
        rec['verdict'] = 'wrong_target_self_reference'
        rec['reason'] = '"Šio įstatymo 5,6,...,37 ir 45 straipsnių" = citing act own arts, misresolved to VIII-1968'
    elif (act, target) == ('XI-1987', 'XI-242'):
        rec['verdict'] = 'renumbering_instruction'
    elif g['ctx_class']:
        rec['verdict'] = g['ctx_class'] if g['ctx_class'] != 'bibliography' else 'bibliography_title_internal'
    elif g['same_law_created']:
        rec['verdict'] = 'LEFTOVER_same_law_created'
    elif not g['adopt_after_repeal']:
        rec['verdict'] = 'spent_instruction'
    else:
        rec['verdict'] = 'LEFTOVER'
    out.append(rec)

leftovers = [r for r in out if r['verdict'].startswith('LEFTOVER')]
print('groups:', len(out), 'rows:', sum(r['count'] for r in out))
print('verdict counts (groups):', Counter(r['verdict'] for r in out))
print('verdict counts (rows):', Counter({v: sum(r['count'] for r in out if r['verdict'] == v)
                                        for v in set(r['verdict'] for r in out)}))
for r in leftovers:
    print('LEFTOVER:', r['act'], r['from_article'], r['target_dok'], r['keys'], r['part'])
assert not leftovers, f'{len(leftovers)} groups without verdict'

# I-2882 probe section (parts=[] in every edition; ordinal-paragraph refs)
probe = {
    'target': 'I-2882', 'genuine_rows': 156,
    'classes': {'genuine_part_absent_at_date': 140, 'genuine_absent_at_date': 16},
    'sample_rows_read': 14,
    'verdict': 'unnumbered_paragraph_convention',
    'evidence': ('all sampled articles have parts=[] in current extraction and in every '
                 'suvestine edition; citing instructions amend ordinal "dalys" '
                 '("Pakeisti 3 straipsnio 2 dalį...") — I-2223-class convention'),
}
json.dump({'groups': out, 'i2882_probe': probe},
          open(os.path.join(B, 'data', 'batch5_verdicts.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('wrote data/batch5_verdicts.json')
print('promotions: 0')
