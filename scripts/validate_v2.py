"""Validate classifier v2 run (pilot_results_v2.json) against v1 baseline.

Reads pilot_results.json (v1) and pilot_results_v2.json from the data root
(BASE or parent), writes data/classifier_v2_validation.json with all metrics.
No hand-transcribed numbers in the report: cite this JSON.
"""
import json, os
from collections import Counter

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def find(rel):
    for cand in [os.path.join(BASE, rel), os.path.join(os.path.dirname(BASE), rel)]:
        if os.path.exists(cand): return cand
    return os.path.join(BASE, rel)

v1 = json.load(open(find('pilot_results.json'), encoding='utf-8'))
v2 = json.load(open(find('pilot_results_v2.json'), encoding='utf-8'))

def is_flag(r):
    if r['result'].startswith(('ok_', 'resolved_', 'eu', 'konst')):
        return ('|targetprov_' in r['result'] and not r['result'].endswith('targetprov_ok')) or \
               ('|pilotprov_' in r['result'] and not r['result'].endswith('pilotprov_ok'))
    return True

def amending_trunc(t):
    t = (t or '').lower()
    return ('pakeitim' in t) or ('papildym' in t)

EXCL = {'IX-1162', 'XII-2607', 'XIII-3349', 'XIV-767'}
per1, per2 = v1['per_act'], v2['per_act']
clean = [a for a, v in per1.items() if v['suvestine_from'] and not amending_trunc(v['title']) and v['dok_nr'] not in EXCL]
clean_set = set(clean)

def rows(d, acts=None):
    out = []
    for r in d['results']:
        if acts is not None and r['act'] not in acts: continue
        if is_flag(r):
            out.append({'act': r['act'], 'dok_nr': r.get('dok_nr'), 'from_article': r['from_article'],
                        'result': r['result'], 'keys': r['keys'], 'part': r.get('part'), 'target': r.get('target'),
                        'target_row': r.get('target_row'), 'ctx': (r.get('ctx') or '')[:220]})
    return out

GOLDEN = [
    ('G1 Kodekso self-ref', 'code_IX-2152', '29-3', ['29-2']),
    ('G2 unknown-law list', 'code_IX-2152', '69', ['93', '94']),
    ('G3 named-law second ref', 'rand_IX-110', '3', ['6']),
    ('G4 duplicate title Energetikos', 'rand_IX-1565', '30', ['16-1']),
    ('G4b duplicate title Energetikos', 'rand_IX-1565', '34', ['16-1']),
    ('G5 EU treaty 140', 'rand_XII-828', '2', ['140']),
    ('G6 named law no quote', 'rand_XIV-3051', '11', ['6']),
]
golden_out = []
for gid, act, fa, keys in GOLDEN:
    hits = [r for r in v2['results'] if r['act'] == act and r['from_article'] == fa and r['keys'] == keys]
    golden_out.append({'id': gid, 'act': act, 'from_article': fa, 'keys': keys,
                       'v2_rows': [{'result': h['result'], 'target': h['target'], 'target_row': h.get('target_row')} for h in hits]})

amending_acts = {a: {'dok_nr': v['dok_nr'], 'flags_v1': per1[a]['flags'] if a in per1 else None,
                     'flags_v2': v['flags'], 'target': v.get('amending_target')}
                 for a, v in per2.items() if v.get('is_amending')}

summary = {
    'v1_counts_prefix': dict(Counter(r['result'].split(':')[0] for r in v1['results']).most_common()),
    'v2_counts_prefix': dict(Counter(r['result'].split(':')[0] for r in v2['results']).most_common()),
    'v1_total_flags': len(rows(v1)),
    'v2_total_flags': len(rows(v2)),
    'v2_clean_subset': {'acts': len(clean), 'articles': sum(per1[a]['articles'] for a in clean),
                        'flag_rows_v1': len(rows(v1, clean_set)), 'flag_rows_v2': len(rows(v2, clean_set)),
                        'flags_v2': rows(v2, clean_set)},
    'golden_cases_v2': golden_out,
    'amending_acts_v2': amending_acts,
    'v2_broken_rows': rows(v2),
}
out = os.path.join(BASE, 'data', 'classifier_v2_validation.json')
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(summary, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f"flags v1={summary['v1_total_flags']} v2={summary['v2_total_flags']}")
print(f"clean flags v1={summary['v2_clean_subset']['flag_rows_v1']} v2={summary['v2_clean_subset']['flag_rows_v2']}")
for g in golden_out:
    print(g['id'], '->', [(h['result'], h['target']) for h in g['v2_rows']])
print('wrote', out)
