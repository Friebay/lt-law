"""Hour 0 baseline snapshot from pilot_results.json.

Reads pilot_results.json (in BASE or parent dir -- it is gitignored/regenerable),
recomputes aggregates with code (no hand transcription), writes
data/baseline_pilot_summary.json. Clean-subset definition replicates
docs/PILOT_REPORT.md: suvestine edition, non-amending per truncated title,
excluding XII-2607/XIII-3349/XIV-767 (amending titles truncated at 70 chars)
and IX-1162 (transitional). Expected: 22 acts / 738 articles.
"""
import json, os
from collections import Counter

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = None
for cand in [os.path.join(BASE, 'pilot_results.json'),
             os.path.join(os.path.dirname(BASE), 'pilot_results.json')]:
    if os.path.exists(cand): SRC = cand; break
if SRC is None: raise SystemExit('pilot_results.json not found in BASE or parent')

d = json.load(open(SRC, encoding='utf-8'))
per, res = d['per_act'], d['results']

def amending_trunc(t):
    t = (t or '').lower()
    return ('pakeitim' in t) or ('papildym' in t)

EXCL = {'IX-1162', 'XII-2607', 'XIII-3349', 'XIV-767'}
clean = [a for a, v in per.items() if v['suvestine_from'] and not amending_trunc(v['title']) and v['dok_nr'] not in EXCL]
clean_set = set(clean)

def is_flag(r):
    return not r['result'].startswith(('ok_', 'resolved_', 'eu', 'konst'))

summary = {
    'source_file': SRC,
    'pilot_acts': len(per),
    'pilot_articles': sum(v['articles'] for v in per.values()),
    'pilot_ref_occurrences': len(res),
    'pilot_result_counts_prefix': dict(Counter(r['result'].split(':')[0] for r in res).most_common()),
    'pilot_broken_act_rows': [
        {'act': r['act'], 'dok_nr': r.get('dok_nr'), 'from_article': r['from_article'],
         'keys': r['keys'], 'target_row': r.get('target_row')}
        for r in res if r['result'].startswith('BROKEN')],
    'clean_subset': {
        'definition': 'suvestine_from present, title (70-char truncated) without pakeitim/papildym, dok_nr not in EXCL',
        'excluded_dok_nr': sorted(EXCL),
        'acts': len(clean),
        'articles': sum(per[a]['articles'] for a in clean),
        'ref_occurrences': sum(1 for r in res if r['act'] in clean_set),
        'acts_list': {a: {'dok_nr': per[a]['dok_nr'], 'articles': per[a]['articles'], 'flags': per[a]['flags']} for a in sorted(clean)},
        'flag_rows': [
            {'act': r['act'], 'dok_nr': r.get('dok_nr'), 'from_article': r['from_article'],
             'result': r['result'], 'keys': r['keys'], 'part': r.get('part'), 'target': r.get('target'),
             'target_row': r.get('target_row'), 'ctx': r.get('ctx', '')[:260]}
            for r in res if r['act'] in clean_set and is_flag(r)],
    },
    'golden_classifier_cases': {
        'note': 'Hand-adjudicated artefacts the v2 classifier must fix without losing true positives LT-001..005.',
        'cases': [
            {'id': 'G1-Kodekso-selfref', 'act': 'code_IX-2152', 'from_article': '29-3',
             'phenomenon': '"Kodekso 29-2 straipsnio" bare code self-reference misread as OTHERLAW, fuzzy-matched to X-2703'},
            {'id': 'G2-unknown-law-list', 'act': 'code_IX-2152', 'from_article': '69',
             'phenomenon': 'list 86,88,89,92,93,94 under Elektroninių ryšių įstatymas fell back to self'},
            {'id': 'G3-unknown-law-list', 'act': 'rand_IX-110', 'from_article': '3',
             'phenomenon': 'Valstybinio socialinio draudimo įstatymo art. 6 misread as self'},
            {'id': 'G4-duplicate-title', 'act': 'rand_IX-1565', 'from_article': '30/34',
             'phenomenon': 'Energetikos įstatymo 16-1 resolved to repealed I-828 instead of in-force IX-884 (candidate RETRACTED hour 0)'},
            {'id': 'G5-eu-treaty', 'act': 'rand_XII-828', 'from_article': '2/33',
             'phenomenon': 'Sutarties dėl ES veikimo art. 140 misread as self_missing:140'},
            {'id': 'G6-named-law-no-quote', 'act': 'rand_XIV-3051', 'from_article': '11',
             'phenomenon': '"Žemės paėmimo ... įstatymo 6 straipsnio 6 dalies" misread as self_part_missing:6'},
        ],
    },
}
out = os.path.join(BASE, 'data', 'baseline_pilot_summary.json')
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(summary, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f"pilot: {summary['pilot_acts']} acts, {summary['pilot_articles']} articles, {summary['pilot_ref_occurrences']} refs")
print(f"clean: {summary['clean_subset']['acts']} acts, {summary['clean_subset']['articles']} articles, "
      f"{summary['clean_subset']['ref_occurrences']} refs, {len(summary['clean_subset']['flag_rows'])} flag rows")
print('wrote', out)
