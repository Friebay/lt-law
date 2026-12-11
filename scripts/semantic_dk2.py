"""Workstream C DK round 2: broad numeric-period sentences grouped by keyword;
cycle-pair definition sentences for manual read."""
import json, os, re
from collections import defaultdict

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = json.load(open(os.path.join(BASE, 'extracted_corpus', 'XII-2603.json'), encoding='utf-8'))
dk = json.load(open(os.path.join(BASE, 'data', 'semantic_dk.json'), encoding='utf-8'))

def sentences(text):
    return [p.strip() for p in re.split(r'(?<=[\.\n])\s+(?=[A-ZĄČĘĖĮŠŲŪŽ\d])', text) if p.strip()]

NUM_PER = re.compile(r'\d+\s*(?:\d+/\d+\s*)?(?:darbo\s+)?(?:dienų|dienas|mėnesių|mėnesius|metų|metus|savaitės|savaites|savačių|valandų|valandas)')
KEYWORDS = ['išbandym', 'įspėj', 'praneš', 'atostog', 'viršvaland', 'terminas', 'sustabdom',
            'nutrauk', 'mokėjim', 'deklarav', 'pateik', 'informav', 'atsiskaitym']
groups = defaultdict(list)
for a in A['articles']:
    for sent in sentences(a.get('norm_text') or ''):
        if NUM_PER.search(sent.lower()) or 'per ' in sent.lower():
            low = sent.lower()
            hit = [k for k in KEYWORDS if k in low]
            if hit:
                clean = re.sub(r'\s+', ' ', sent)[:330]
                for k in hit:
                    groups[k].append((a['key'], clean))

for k in KEYWORDS:
    rows = groups.get(k, [])
    if not rows:
        continue
    # dedupe by sentence head
    seen = set()
    uniq = []
    for art, s in rows:
        if s[:90] not in seen:
            seen.add(s[:90])
            uniq.append((art, s))
    print(f"\n=== keyword {k}: {len(uniq)} sentences ===")
    for art, s in uniq[:25]:
        print(f"  art{art}: {s[:300]}")

print('\n=== cycle pair definition sentences ===')
want = {'verslo perdavėjas', 'verslo perėmėjas', 'laikinasis darbuotojas',
        'laikinojo įdarbinimo įmonė', 'laikinojo darbo naudotojas', 'Laikinojo darbo sutartis'}
for d in dk['definitions_sample']:
    pass
defs = dk.get('definitions_sample', [])
# definitions_sample truncated to 40 in pilot; re-extract sentences containing want terms from text
joined_by_art = {a['key']: (a.get('norm_text') or '') for a in A['articles']}
for a in A['articles']:
    for sent in sentences(a.get('norm_text') or ''):
        low = sent.lower()
        for w in want:
            if w.lower() in low and ('–' in sent or 'toliau' in low):
                print(f"art{a['key']} [{w}]: {re.sub(chr(92)+'s+',' ',sent)[:330]}")
                break
