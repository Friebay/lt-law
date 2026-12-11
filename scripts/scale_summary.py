"""Generate data/corpus_summary.json from corpus_results.json (base run)."""
import json, os, re
from collections import Counter

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
d = json.load(open(os.path.join(BASE, 'corpus_results.json'), encoding='utf-8'))
per, res = d['per_act'], d['results']
def is_flag(r):
    if r['result'].startswith(('ok_', 'resolved_', 'eu', 'konst')):
        return ('|prov_' in r['result'] or '|sample9prov_' in r['result']) and not r['result'].endswith('prov_ok')
    return True
flags = [r for r in res if is_flag(r)]

man = {}
for l in open(os.path.join(BASE, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l); man[m['dok_nr']] = m

def looks_amending_title(t):
    low = (t or '').lower()
    if 'ratifikav' in low: return False
    return bool(re.search(r'(pakeitimo|papildymo)(\s+įstatymas)?\s*$', low.strip())
                or re.search(r'(pakeitimo|papildymo)\s+ir\s+', low)
                or (low.strip().startswith('dėl ') and ('pakeitimo' in low or 'papildymo' in low)))

suspect = {dok for dok, m in man.items() if m['category'] == 'base' and looks_amending_title(m['pavadinimas'])}
def biblio(r): return 'Žin.,' in (r.get('ctx') or '')

summary = {
    'acts': len(per), 'articles': sum(v['articles'] for v in per.values()), 'refs': len(res),
    'acts_with_suvestine': sum(1 for v in per.values() if v['suvestine_from']),
    'counts_prefix': dict(Counter(r['result'].split(':')[0].split('|')[0] for r in res).most_common()),
    'flags_total': len(flags),
    'flags_by_prefix': dict(Counter(r['result'].split(':')[0] for r in flags).most_common()),
    'flags_by_source': dict(Counter('suvestine' if r.get('source_suvestine') else 'legalact' for r in flags)),
    'flags_bibliography_ctx': sum(1 for r in flags if biblio(r)),
    'flags_in_suspect_amending_base_acts': sum(1 for r in flags if r['dok_nr'] in suspect),
    'suspect_amending_base_acts': len(suspect),
    'flags_top_acts': {k: c for k, c in Counter(r['act'] for r in flags).most_common(15)},
    'placeholder_tier_rows': [
        {'act': r['act'], 'dok_nr': r.get('dok_nr'), 'from_article': r['from_article'], 'result': r['result'],
         'keys': r['keys'], 'part': r.get('part'), 'suvestine_from': r.get('source_suvestine'),
         'target_row': r.get('target_row'), 'ctx': (r.get('ctx') or '')[:200]}
        for r in flags if 'repealed_placeholder' in r['result'] or 'part_repealed' in r['result']],
}
out = os.path.join(BASE, 'data', 'corpus_summary.json')
json.dump(summary, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f"acts={summary['acts']} articles={summary['articles']} refs={summary['refs']} flags={summary['flags_total']}")
print('wrote', out)
