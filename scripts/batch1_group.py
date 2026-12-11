import json, os
from collections import Counter, defaultdict
import os
B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
d = json.load(open(B + r'\temporal_results.json', encoding='utf-8'))
rows = [r for r in d['rows'] if r['temporal_class'] == 'genuine_repealed_before_date']
print('rows:', len(rows))
# group by (citing act, from_article, target_dok, tuple(keys), part)
groups = defaultdict(list)
for r in rows:
    key = (r['act'], r['from_article'], r['target_dok'], tuple(r['keys']), r.get('part'))
    groups[key].append(r)
print('distinct groups:', len(groups))
for k, v in sorted(groups.items(), key=lambda kv: kv[1][0].get('repeal_date') or ''):
    r0 = v[0]
    print(f"\nGROUP x{len(v)} | {k[0]} art{k[1]} -> {k[2]} {list(k[3])} part={k[4]} repeal={r0.get('repeal_date')} ref={r0.get('ref_date')} src={r0['source_file']}")
    print('  ctx:', r0['ctx'][:230])
# also dump groups json for next steps
out = []
for k, v in groups.items():
    r0 = v[0]
    out.append({'act': k[0], 'dok_nr': r0.get('dok_nr'), 'from_article': k[1], 'target_dok': k[2],
                'target_did': r0.get('target_did'), 'keys': list(k[3]), 'part': k[4],
                'repeal_date': r0.get('repeal_date'), 'ref_date': r0.get('ref_date'),
                'source_file': r0['source_file'], 'count': len(v),
                'edition_from': r0.get('edition_from'), 'edition_to': r0.get('edition_to'),
                'ctxs': [x['ctx'] for x in v][:3]})
json.dump(out, open(B + r'\data\batch1_groups.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\nwrote batch1_groups.json with', len(out), 'groups')
print('\nby target:', Counter(r['target_dok'] for r in rows).most_common(12))
print('by citing act:', Counter(r['act'] for r in rows).most_common(12))
