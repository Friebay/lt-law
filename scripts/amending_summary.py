"""Generate data/amending_summary.json from amending_results.json."""
import json, os, re
from collections import Counter

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
d = json.load(open(os.path.join(BASE, 'amending_results.json'), encoding='utf-8'))
per, res = d['per_act'], d['results']
def is_flag(r):
    if r['result'].startswith(('ok_', 'resolved_', 'eu', 'konst')):
        return ('|prov_' in r['result'] or '|sample9prov_' in r['result']) and not r['result'].endswith('prov_ok')
    return True
flags = [r for r in res if is_flag(r)]

unres_targets = {a: v['amending_target'] for a, v in per.items()
                 if v.get('is_amending') and not isinstance(v.get('amending_target'), dict)}

summary = {
    'acts': len(per), 'articles': sum(v['articles'] for v in per.values()), 'refs': len(res),
    'counts_prefix': dict(Counter(r['result'].split(':')[0].split('|')[0] for r in res).most_common()),
    'flags_total': len(flags),
    'flags_by_prefix': dict(Counter(r['result'].split(':')[0] for r in flags).most_common()),
    'target_unresolved_acts': len(unres_targets),
    'target_unresolved_sample': dict(list(unres_targets.items())[:15]),
    'flags_top_acts': {k: c for k, c in Counter(r['act'] for r in flags).most_common(20)},
    'decimal_key_flags': sum(1 for r in flags if any(re.fullmatch(r'\d+\.\d+', k) for k in r['keys'])),
    'decimal_key_refs_total': sum(1 for r in res if any(re.fullmatch(r'\d+\.\d+', k) for k in r['keys'])),
    'targetprov_by_target_act': {k: c for k, c in Counter((r.get('target_row') or {}).get('dok_nr') for r in flags
                                   if '|prov_' in r['result'] or '|sample9prov_' in r['result']).most_common(20)},
}
out = os.path.join(BASE, 'data', 'amending_summary.json')
json.dump(summary, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f"acts={summary['acts']} articles={summary['articles']} refs={summary['refs']} flags={summary['flags_total']}")
print('counts:', summary['counts_prefix'])
print('flags:', summary['flags_by_prefix'])
print('target unresolved acts:', summary['target_unresolved_acts'])
print('wrote', out)
