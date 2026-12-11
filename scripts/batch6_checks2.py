"""Batch 6 checks round 2: parallel ABĮ acts current keys; XIII-2077 exception;
XIV-2340 sequential-instruction structure."""
import json, os, re

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for t in ['I-528', 'VIII-1835']:
    cur = json.load(open(os.path.join(B, 'extracted_corpus', t + '.json'), encoding='utf-8'))
    ks = [a['key'] for a in cur.get('articles', [])]
    print(t, 'articles:', len(ks), 'has 26-1:', '26-1' in ks, '26-2:', '26-2' in ks,
          '78:', '78' in ks, '80:', '80' in ks, 'max:', ks[-5:])

bv = json.load(open(os.path.join(B, 'data', 'batch2_verdicts.json'), encoding='utf-8'))['rows']
gen = [r for r in bv if r.get('doc_verdict', '').startswith('genuine')]
for r in gen:
    if r['target_dok'] == 'XIII-2077' and 'užsieniečių' not in (r.get('ctx') or '').lower():
        print('\nXIII-2077 exception:', r['act'], r['keys'], r['part'], '|', (r.get('ctx') or '')[:250])

p = os.path.join(B, 'extracted_corpus', 'XIV-2340.json')
A = json.load(open(p, encoding='utf-8'))
arts = {a['key']: a for a in A.get('articles', [])}
for ak in ['5', '10']:
    txt = (arts.get(ak, {}).get('norm_text') or '').replace('\n', ' ')
    print(f"\nXIV-2340 a{ak} head: {txt[:700]}")
