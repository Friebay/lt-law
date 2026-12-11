import json, os, re
import os
B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
verdicts = json.load(open(B + r'\data\batch1_verdicts.json', encoding='utf-8'))
gen = [v for v in verdicts if v['verdict'].startswith('genuine')]
print('genuine groups:', len(gen))
def load_citing(act):
    p = os.path.join(B, 'extracted_corpus', act + '.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
man = {}
for l in open(B + r'\data\corpus_manifest.jsonl', encoding='utf-8'):
    m = json.loads(l); man[m['dok_nr']] = m
for i, v in enumerate(gen, 1):
    A = load_citing(v['act'])
    title = (man.get(v['dok_nr']) or {}).get('pavadinimas', '')[:95]
    print(f"\n[{i}] {v['verdict']} | {v['act']} art{v['from_article']} -> {v['target_dok']} {v['keys']} part={v.get('part')} repeal={v.get('repeal_date')} ref={v.get('ref_date')} created={v.get('same_law_created')}")
    print(f"    citing title: {title}")
    if A:
        arts = {a['key']: a for a in A['articles']}
        a = arts.get(v['from_article'])
        if a:
            nt = a['norm_text']
            for m in re.finditer(r'straipsni', nt):
                window = nt[max(0, m.start()-45):m.start()]
                if any(re.search(r'(?<![\d.])' + re.escape(k) + r'(?![\d])', window) for k in v['keys']):
                    s0 = max(nt.rfind('. ', 0, m.start()), nt.rfind('; ', 0, m.start()))
                    s1 = nt.find('. ', m.end())
                    print('    SENT:', nt[max(0, s0+1):(s1 if s1 > 0 else m.end()+200)][:420])
                    break
