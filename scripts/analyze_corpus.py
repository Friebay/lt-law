"""Analyze corpus_results.json: counts, flag classes, grouping by target/repealer."""
import json, os, re
from collections import Counter, defaultdict

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(BASE, 'corpus_results.json')
d = json.load(open(SRC, encoding='utf-8'))
per, res = d['per_act'], d['results']

def is_flag(r):
    if r['result'].startswith(('ok_', 'resolved_', 'eu', 'konst')):
        return ('|prov_' in r['result'] or '|sample9prov_' in r['result']) and not r['result'].endswith('prov_ok')
    return True

flags = [r for r in res if is_flag(r)]
print(f"acts={len(per)} articles={sum(v['articles'] for v in per.values())} refs={len(res)} flags={len(flags)}")
print('\ncounts by result prefix:')
for k, c in Counter(r['result'].split(':')[0].split('|')[0] for r in res).most_common():
    print(f'  {k}: {c}')
print('\nflags by prefix:')
for k, c in Counter(r['result'].split(':')[0] for r in flags).most_common():
    print(f'  {k}: {c}')
print('\nflags by act (top 25):')
for k, c in Counter(r['act'] for r in flags).most_common(25):
    print(f'  {k} dok={per[k]["dok_nr"]} flags={c} art={per[k]["articles"]} suv={per[k]["suvestine_from"]} | {per[k]["title"][:60]}')
print('\nself repealed-placeholder/missing grouped by (act -> missing key):')
g = Counter()
for r in flags:
    if r['result'].startswith('self_'):
        g[(r['act'], r['dok_nr'], tuple(r['keys']), r.get('part'))] += 1
for k, c in g.most_common(30):
    print(f'  {c}x {k}')
print('\nprov-level flags grouped by target act:')
g2 = Counter()
for r in flags:
    if '|prov_' in r['result'] or '|sample9prov_' in r['result']:
        tr = r.get('target_row') or {}
        g2[(tr.get('dok_nr'), tr.get('pavadinimas', '')[:50], r['result'].split('|')[-1])] += 1
for k, c in g2.most_common(30):
    print(f'  {c}x {k}')
print('\nBROKEN_ACT rows:')
for r in flags:
    if r['result'].startswith('BROKEN'):
        print(' ', r['act'], r.get('dok_nr'), 'art', r['from_article'], r['keys'], '->', (r.get('target_row') or {}).get('dok_nr'), '|', r['ctx'][:140])
print('\nunresolved otherlaw sample (20):')
n = 0
for r in res:
    if r['result'] == 'unresolved_otherlaw' and n < 20:
        print(' ', r['act'], 'art', r['from_article'], r['keys'], r.get('identifiers'), '|', r['ctx'][:140]); n += 1
docs = sum(1 for v in per.values() if v['suvestine_from'])
print(f'\nacts with suvestine marker: {docs}/{len(per)}')
