"""Batch 6 spot round 3: target titles + full-text substring search in
adoption DOCX norm_texts; LT-009 entry check."""
import json, os, re

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = open(os.path.join(B, 'scripts', 'extract_corpus.py'), encoding='utf-8').read().split("def work(")[0]
ns = {'__file__': os.path.join(B, 'scripts', 'extract_corpus.py')}
exec(src, ns)
parse_docx = ns['parse_docx']

man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m
for t in ['I-528', 'VIII-1835', 'IX-1892', 'IX-948', 'VIII-866', 'VIII-1316', 'IX-743']:
    print(t, ':', (man.get(t) or {}).get('pavadinimas', '')[:160])

err = json.load(open(os.path.join(B, 'rezultatai', 'errori.json'), encoding='utf-8'))
lt9 = [e for e in err if e['id'] == 'LT-009'][0]
print('\nLT-009:', lt9['cituojantis_aktas'], 'art', lt9['cituojantis_straipsnis'], '->',
      lt9['cituojamas_aktas'], lt9['cituojamas_straipsnis'], 'repealed', lt9['tikslas_panaikintas'], lt9['panaikinantis_istatymas'])

bv = json.load(open(os.path.join(B, 'data', 'batch2_verdicts.json'), encoding='utf-8'))['rows']
SPECS = [('IX-120', 'I-528', '78'), ('XI-564', 'VIII-1835', '26-1'),
         ('IX-2217', 'IX-1892', '11'), ('IX-1389', 'IX-948', '8'),
         ('IX-923', 'VIII-866', '4'), ('IX-564', 'VIII-1316', '69')]
for act, target, key in SPECS:
    r = next(x for x in bv if x['act'] == act and x['target_dok'] == target)
    path = os.path.join(B, 'batch1_docx', f"{r['target_did']}_{r.get('suvestines_id')}.docx".replace('/', '_'))
    P = parse_docx(path)
    pat = re.escape(key) + r'\s+straipsnis'
    hits = [(a['key'], (a.get('norm_text') or '')[max(0, m.start() - 60):m.start() + 90].replace('\n', ' '))
            for a in P['articles'] for m in [re.search(pat, a.get('norm_text') or '')] if m]
    print(f"\n{act}->{target} '{key} straipsnis' substring hits: {len(hits)}")
    for h in hits[:3]:
        print('  ', h)
    if P['articles']:
        print('  first article keys:', [a['key'] for a in P['articles'][:6]], 'count:', len(P['articles']))
