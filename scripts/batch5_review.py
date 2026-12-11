"""Batch 5 review printer: for prefilter-survivor groups (adopt>=repeal, no
ctx class, not same-law-created) print the full citing sentence from the
extracted citing article and the adoption-edition suvestine row."""
import json, os, re

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
gs = json.load(open(os.path.join(B, 'data', 'batch5_groups.json'), encoding='utf-8'))

print('excluded promoted:')
for g in gs:
    if g.get('excluded_promoted'):
        print(' ', g['act'], '->', g['target_dok'], g['keys'], 'part', g['part'], 'x', g['count'])

cache = {}
def citing_article(act, art):
    if act not in cache:
        p = os.path.join(B, 'extracted_corpus', act + '.json')
        cache[act] = {a['key']: a for a in json.load(open(p, encoding='utf-8')).get('articles', [])} \
            if os.path.exists(p) else {}
    return cache[act].get(str(art), {})

surv = [g for g in gs if not g.get('excluded_promoted') and g['adopt_after_repeal']
        and not g['ctx_class'] and not g['same_law_created']]
print('survivors:', len(surv))
for g in surv:
    a = citing_article(g['act'], g['from_article'])
    txt = (a.get('norm_text') or '').replace('\n', ' ')
    k = g['keys'][0]
    m = re.search(r'.{0,90}' + re.escape(k) + r' straipsni.{0,280}', txt)
    print(f"\n{g['act']} a{g['from_article']} -> {g['target_dok']} {g['keys']} p{g['part']} "
          f"adopt={g['adopt_date']} repeal={g['repeal_date']} src={g['source_file']}")
    print('  ED03:', g.get('adoption_edition_articles'))
    print('  CUR :', g.get('target_current'))
    print('  SENT:', (m.group(0) if m else txt[:320]))
