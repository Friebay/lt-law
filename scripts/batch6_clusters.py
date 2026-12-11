"""Batch 6: profile genuine_docx clusters from regenerated batch2_verdicts."""
import json, os, sys
from collections import Counter, defaultdict

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m

bv = json.load(open(os.path.join(B, 'data', 'batch2_verdicts.json'), encoding='utf-8'))['rows']
gen = [r for r in bv if r.get('doc_verdict', '').startswith('genuine')]
print('genuine_docx:', len(gen))
print('operative:', Counter(bool(r.get('operative_instruction')) for r in gen))
targets = sys.argv[1:] or ['IX-743', 'I-678', 'XIII-2077', 'I-528', 'IX-1225', 'XIII-1127',
                           'XIV-164', 'IX-118', 'VIII-1835', 'I-1001', 'I-549', 'VIII-1756',
                           'I-1143', 'XII-1869']
for t in targets:
    rs = [r for r in gen if r['target_dok'] == t]
    if not rs:
        continue
    print(f"\n=== {t} ({man.get(t, {}).get('pavadinimas', '')[:90]}) rows={len(rs)} "
          f"verdicts={dict(Counter(r['doc_verdict'] for r in rs))} operative={sum(1 for r in rs if r.get('operative_instruction'))}")
    print('  citing:', Counter(r['act'] for r in rs).most_common(6))
    print('  keys:', Counter(tuple(r['keys'] or []) for r in rs).most_common(6))
    for r in rs[:3]:
        print(f"  {r['act']} a{r['from_article']} {r['keys']} p{r['part']} adopt={r.get('adopt_date')} | {(r.get('ctx') or '')[:150]}")
        print(f"    title: {(man.get(r['act']) or {}).get('pavadinimas', '')[:150]}")

print('\n=== operative genuine_docx rows NOT in profiled targets (promotion scan) ===')
prof = set(targets)
ops = [r for r in gen if r.get('operative_instruction') and r['target_dok'] not in prof]
print('count:', len(ops), 'targets:', Counter(r['target_dok'] for r in ops).most_common(15))
for r in ops[:40]:
    print(f"{r['doc_verdict']} | {r['act']} a{r['from_article']} -> {r['target_dok']} {r['keys']} p{r['part']} adopt={r.get('adopt_date')} | {(r.get('ctx') or '')[:130]}")
