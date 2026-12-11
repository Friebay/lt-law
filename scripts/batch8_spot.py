"""Batch 8 spot: raw DOCX heading search for hyphen/superscript articles in
VIII-1234 (36-1) and I-533 (10-3, 32-1) adoption editions."""
import json, os, re, zipfile
import xml.etree.ElementTree as ET

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
bv = json.load(open(os.path.join(BASE, 'data', 'batch2_verdicts.json'), encoding='utf-8'))['rows']

def raw_text(path):
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read('word/document.xml'))
    return ' '.join(t for t in root.itertext() if t and t.strip())

SPECS = [('XII-1317', 'VIII-1234', '36-1'), ('XI-283', 'VIII-1234', '9-1'),
         ('XIII-3127', 'I-533', '10-3'), ('XIII-3380', 'I-533', '32-1'),
         ('XI-564', 'VIII-1835', '26-1')]
sup = {'1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'}
for act, target, key in SPECS:
    rs = [r for r in bv if r['act'] == act and r['target_dok'] == target]
    if not rs:
        print(f'no rows {act}->{target}')
        continue
    r = rs[0]
    path = os.path.join(BASE, 'batch1_docx', f"{r['target_did']}_{r.get('suvestines_id')}.docx".replace('/', '_'))
    print(f"\n{act} -> {target} key={key} verdict={r['doc_verdict']} exists={os.path.exists(path)}")
    if not os.path.exists(path):
        continue
    txt = raw_text(path)
    base, _, suf = key.partition('-')
    variants = [key, f"{base}–{suf}", f"{base}{sup.get(suf, '')}"]
    for v in variants:
        hits = [m.start() for m in re.finditer(re.escape(v) + r'\s*straipsnis', txt)]
        print(f"  variant {v!r} heading hits: {len(hits)}")
        for h in hits[:1]:
            print('   ', txt[max(0, h - 80):h + 160].replace('\n', ' '))
    # any occurrence at all
    print(f"  raw occurrences of '{key}': {txt.count(key)}")
