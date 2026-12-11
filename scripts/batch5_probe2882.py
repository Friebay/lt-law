"""Batch 5 probe: I-2882 cluster (156 genuine rows, 140 part-absent).
Sample 14 rows across top citing acts x top keys; for each: citing ctx, current
extraction part structure of target article, suvestine adoption-edition row."""
import json, os
from collections import Counter

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def find(rel):
    for cand in [os.path.join(B, rel), os.path.join(os.path.dirname(B), rel)]:
        if os.path.exists(cand):
            return cand
    return os.path.join(B, rel)

rows = json.load(open(find('temporal_results.json'), encoding='utf-8'))['rows']
gen = [r for r in rows if r['temporal_class'].startswith('genuine') and r['target_dok'] == 'I-2882']
print('I-2882 genuine rows:', len(gen), Counter(r['temporal_class'] for r in gen))

man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m
suv = json.load(open(find('suvestine_targets.json'), encoding='utf-8'))
cur = json.load(open(os.path.join(B, 'extracted_corpus', 'I-2882.json'), encoding='utf-8'))
curarts = {a['key']: a for a in cur.get('articles', [])}
print('I-2882 current articles:', len(curarts))

def edition_at(did, date):
    best = None
    for e in suv.get(did, []):
        frm = (e.get('from') or '')[:10]
        if frm <= date and (best is None or frm > (best.get('from') or '')[:10]):
            best = e
    return best

# sample: top (act,key,part) combos, 1 row each, cap 14
combos = Counter((r['act'], tuple(r['keys'] or []), r.get('part')) for r in gen)
seen, sample = set(), []
for (act, keys, part), n in combos.most_common():
    if act in seen and len(sample) > 6:
        continue
    r = next(x for x in gen if x['act'] == act and tuple(x['keys'] or []) == keys and x.get('part') == part)
    sample.append(r)
    seen.add(act)
    if len(sample) >= 14:
        break

did = gen[0]['target_did']
for r in sample:
    adopt = (man.get(r['dok_nr']) or {}).get('priimtas', '?')
    ed = edition_at(did, adopt[:10]) if adopt else None
    k = (r['keys'] or ['?'])[0]
    ca = curarts.get(k, {})
    print(f"\n{r['act']} (adopt {adopt}) a{r['from_article']} -> I-2882 {r['keys']} part={r.get('part')} "
          f"class={r['temporal_class']} ref={r.get('ref_date')}")
    print('  CUR parts:', sorted((ca.get('parts') or {}).keys()), 'placeholder:', ca.get('placeholder'),
          'repeal:', ca.get('repeal_date'))
    print('  ED@adopt:', (ed or {}).get('from'), (ed or {}).get('articles', {}).get(k))
    print('  CTX:', (r.get('ctx') or '')[:230])
