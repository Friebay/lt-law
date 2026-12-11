"""Batch 6: profile one target cluster from fresh triage survivors."""
import json, os, sys
from collections import Counter

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
target = sys.argv[1] if len(sys.argv) > 1 else 'VIII-1756'
man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m
print(target, ':', man.get(target, {}).get('pavadinimas'))
p = os.path.join(B, 'extracted_corpus', target + '.json')
if os.path.exists(p):
    cur = json.load(open(p, encoding='utf-8'))
    arts = cur.get('articles', [])
    print('current articles:', len(arts), 'parts=[] count:', sum(1 for a in arts if not a.get('parts')))

tri = json.load(open(os.path.join(B, 'data', 'batch2_triage.json'), encoding='utf-8'))['rows']
rs = [r for r in tri if r['target_dok'] == target]
print('triage rows:', len(rs), Counter(r['triage'] for r in rs))
surv = [r for r in rs if r['triage'].startswith('survivor')]
for r in surv:
    print(f"{r['act']} (adopt {r.get('adopt_date')}) a{r['from_article']} -> {target} {r['keys']} "
          f"p{r['part']} instr={r.get('operative_instruction')} | {(r.get('ctx') or '')[:170]}")
    print('   citing title:', (man.get(r['act']) or {}).get('pavadinimas', '')[:170])
