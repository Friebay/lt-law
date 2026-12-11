"""Batch 6 targeted checks: IX-923 title; XI-564 creation of ABĮ 26-1;
IX-743 XI-2090/IX-2171 fusion keys; XIII-2077/IX-1225 ctx/title asserts."""
import json, os, re

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m
bv = json.load(open(os.path.join(B, 'data', 'batch2_verdicts.json'), encoding='utf-8'))['rows']
gen = [r for r in bv if r.get('doc_verdict', '').startswith('genuine')]

print('IX-923 title:', man.get('IX-923', {}).get('pavadinimas'))
print('XI-564 title:', man.get('XI-564', {}).get('pavadinimas'))
p = os.path.join(B, 'extracted_corpus', 'XI-564.json')
A = json.load(open(p, encoding='utf-8'))
txt = '\n'.join(a.get('norm_text') or '' for a in A.get('articles', []))
for pat in [r'Papildyti[^\n]{0,120}26-1', r'26-1 straipsniu', r'Pakeisti 26-1']:
    ms = re.findall(pat, txt)
    print(f'XI-564 pattern {pat!r}: {len(ms)} hits', ms[:2])

print('\nIX-743 XI-2090/IX-2171 rows:')
for r in gen:
    if r['target_dok'] == 'IX-743' and r['act'] in ('XI-2090', 'IX-2171'):
        print(f"  {r['act']} {r['keys']} p{r['part']} | {(r.get('ctx') or '')[:140]}")

r2077 = [r for r in gen if r['target_dok'] == 'XIII-2077']
nuz = sum(1 for r in r2077 if 'užsieniečių' in (r.get('ctx') or '').lower())
print(f'\nXIII-2077 rows with užsieniečių in ctx: {nuz}/{len(r2077)}; keys:', {tuple(r["keys"]) for r in r2077})

r1225 = [r for r in gen if r['target_dok'] == 'IX-1225']
civ = sum(1 for r in r1225 if 'civilinės saugos' in (man.get(r['act']) or {}).get('pavadinimas', '').lower())
print(f'IX-1225 rows citing civilinės saugos acts: {civ}/{len(r1225)}')
for r in r1225:
    if 'civilinės saugos' not in (man.get(r['act']) or {}).get('pavadinimas', '').lower():
        print('  NONCIV:', r['act'], (man.get(r['act']) or {}).get('pavadinimas', '')[:140], '|', (r.get('ctx') or '')[:120])

print('\nVIII-1835 citing:')
for r in [x for x in gen if x['target_dok'] == 'VIII-1835']:
    print(f"  {r['act']} a{r['from_article']} {r['keys']} p{r['part']} instr={r.get('operative_instruction')} | {(r.get('ctx') or '')[:130]}")
