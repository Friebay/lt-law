"""Batch 5 Q1: group genuine_repealed_before_date rows (post-chase temporal pool),
exclude already-promoted LT-010..012 groups, enrich with adoption date, target
repeal date (current extraction + suvestine table), context class (batch1
heuristics) and same-law creation flag. Output: data/batch5_groups.json.
"""
import json, os, re
from collections import Counter, defaultdict

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def find(rel):
    for cand in [os.path.join(B, rel), os.path.join(os.path.dirname(B), rel)]:
        if os.path.exists(cand):
            return cand
    return os.path.join(B, rel)

def d10(s):
    return (s or '')[:10] or None

def iso(n):
    s = str(n or '')
    return f'{s[:4]}-{s[4:6]}-{s[6:]}' if len(s) == 8 else None

# already promoted in batch 1 (exclude from Q1 queue, keep count for reconciliation)
PROMOTED = [
    ('XII-1818', 'IX-994', ('149',), None),
    ('XII-1818', 'IX-994', ('150',), None),
    ('XIV-635', 'IX-2135', ('63',), '3'),
    ('XIV-2406', 'VIII-450', ('11',), None),
]

rows = json.load(open(find('temporal_results.json'), encoding='utf-8'))['rows']
q1 = [r for r in rows if r['temporal_class'] == 'genuine_repealed_before_date']
print('Q1 rows:', len(q1))

man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m

suv = json.load(open(find('suvestine_targets.json'), encoding='utf-8'))

def target_repeal_current(target_dok, keys):
    p = os.path.join(B, 'extracted_corpus', target_dok + '.json')
    if not os.path.exists(p):
        return {}
    A = json.load(open(p, encoding='utf-8'))
    arts = {a['key']: a for a in A.get('articles', [])}
    out = {}
    for k in keys:
        a = arts.get(k)
        if a:
            out[k] = {'placeholder': bool(a.get('placeholder')),
                      'repeal_date': iso(a.get('repeal_date')),
                      'parts': sorted(a.get('parts', {}).keys())}
        else:
            out[k] = {'absent_current': True}
    return out

def edition_at(did, date):
    """suvestine edition valid at ISO date (from <= date < to)."""
    if not did or not date or did not in suv:
        return None
    best = None
    for e in suv[did]:
        frm = (e.get('from') or '')[:10]
        to = (e.get('to') or '9999-12-31')[:10]
        if frm <= date < to:
            return e
        if frm <= date and (best is None or frm > (best.get('from') or '')[:10]):
            best = e
    return best

citing_cache = {}
def citing_text(act):
    if act not in citing_cache:
        p = os.path.join(B, 'extracted_corpus', act + '.json')
        txt = ''
        if os.path.exists(p):
            A = json.load(open(p, encoding='utf-8'))
            txt = '\n'.join(a.get('norm_text') or '' for a in A.get('articles', []))
        citing_cache[act] = txt
    return citing_cache[act]

def ctx_class(ctx):
    c = (ctx or '').lower()
    if 'vizų kodekso' in c:
        return 'wrong_target_eu_visa_code'
    if 'pripažinti netekus' in c or 'pripažinti netekusi' in c:
        return 'repealer_context'
    if 'įsigalioja' in c and ('išskyrus' in c or 'įsigalioja 20' in c):
        return 'entry_into_force_list'
    if 'žin.,' in (ctx or ''):
        return 'bibliography'
    return None

groups = defaultdict(list)
for r in q1:
    key = (r['act'], r['from_article'], r['target_dok'], tuple(r['keys']), r.get('part'))
    groups[key].append(r)

out, excluded = [], []
for (act, from_art, target, keys, part), v in sorted(groups.items()):
    r0 = v[0]
    mrow = man.get(r0.get('dok_nr') or act) or {}
    adopt = d10(mrow.get('priimtas')) or d10(mrow.get('isigalioja'))
    rec = {
        'act': act, 'dok_nr': r0.get('dok_nr'), 'from_article': from_art,
        'target_dok': target, 'target_did': r0.get('target_did'),
        'keys': list(keys), 'part': part, 'count': len(v),
        'ref_date': r0.get('ref_date'), 'adopt_date': adopt,
        'in_force_date': d10(mrow.get('isigalioja')),
        'source_file': r0['source_file'],
        'ctxs': [x['ctx'] for x in v][:4],
        'ctx_class': ctx_class(r0.get('ctx')),
        'target_current': target_repeal_current(target, list(keys)),
    }
    # repeal date: from current extraction placeholders, else suvestine history
    rd = None
    for k, info in rec['target_current'].items():
        if info.get('repeal_date'):
            rd = info['repeal_date']
            break
    if not rd and r0.get('target_did') in suv:
        for e in suv[r0['target_did']]:
            for k in keys:
                a = e.get('articles', {}).get(k)
                if a and a.get('repeal_date'):
                    rd = str(a['repeal_date'])[:10]
    rec['repeal_date'] = rd
    rec['adopt_after_repeal'] = bool(adopt and rd and adopt >= rd)
    ed = edition_at(r0.get('target_did'), adopt) if adopt else None
    rec['adoption_edition_from'] = (ed or {}).get('from')
    rec['suvestines_id'] = (ed or {}).get('suvestines_id')
    if ed:
        rec['adoption_edition_articles'] = {
            k: ed.get('articles', {}).get(k) for k in keys}
    # same-law creation heuristic (batch1 pattern)
    alltext = citing_text(act)
    created = False
    for k in keys:
        if re.search(r'[Pp]apildyti[^\n]{0,140}' + re.escape(k) + r'(?![\d\-])', alltext):
            created = True
    rec['same_law_created'] = created
    if (act, target, keys, part) in PROMOTED:
        rec['excluded_promoted'] = True
        excluded.append(rec)
    out.append(rec)

json.dump(out, open(os.path.join(B, 'data', 'batch5_groups.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('groups:', len(out), 'excluded-promoted groups:', len(excluded),
      'rows in excluded:', sum(r['count'] for r in excluded))
queue = [r for r in out if not r.get('excluded_promoted')]
print('queue groups:', len(queue), 'queue rows:', sum(r['count'] for r in queue))
print('ctx_class:', Counter(r['ctx_class'] for r in queue))
print('adopt_after_repeal:', Counter(r['adopt_after_repeal'] for r in queue))
print('same_law_created:', Counter(r['same_law_created'] for r in queue))
print('\n--- adopt_after_repeal AND no ctx_class AND not same_law_created ---')
for r in queue:
    if r['adopt_after_repeal'] and not r['ctx_class'] and not r['same_law_created']:
        print(f"x{r['count']} | {r['act']} (adopt {r['adopt_date']}) art{r['from_article']} -> "
              f"{r['target_dok']} {r['keys']} part={r['part']} repeal={r['repeal_date']} "
              f"cur={r['target_current']}")
        print('   ctx:', (r['ctxs'][0] or '')[:200])
print('\nwrote data/batch5_groups.json')
