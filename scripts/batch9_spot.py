"""Batch 9 spot: raw DOCX heading/part searches for unresolved clusters."""
import json, os, re, zipfile
import xml.etree.ElementTree as ET

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
bv = json.load(open(os.path.join(BASE, 'data', 'batch2_verdicts.json'), encoding='utf-8'))['rows']

def raw_text(path):
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read('word/document.xml'))
    return ' '.join(t for t in root.itertext() if t and t.strip())

sup = {'1': '¹', '2': '²', '3': '³'}
SPECS = [('IX-564', 'VIII-1316', '69', '2'), ('XI-84', 'VIII-1316', '24', '2'),
         ('XII-1048', 'I-796', '65-1', None), ('XIV-347', 'IX-2135', '57-1', '2'),
         ('XI-2199', 'IX-785', '147-2', '2'), ('XII-149', 'I-2455', '13', '1'),
         ('XI-756', 'VIII-808', '12', '2')]
for act, target, key, part in SPECS:
    rs = [r for r in bv if r['act'] == act and r['target_dok'] == target and key in (r['keys'] or [])]
    if not rs:
        print(f'no rows {act}->{target} {key}')
        continue
    r = rs[0]
    path = os.path.join(BASE, 'batch1_docx', f"{r['target_did']}_{r.get('suvestines_id')}.docx".replace('/', '_'))
    print(f"\n{act} -> {target} key={key} part={part} verdict={r['doc_verdict']} exists={os.path.exists(path)}")
    if not os.path.exists(path):
        continue
    txt = raw_text(path)
    base, _, suf = key.partition('-')
    variants = [key, f"{base}{sup.get(suf, '')}"] if suf else [key]
    for v in variants:
        hits = [m.start() for m in re.finditer(re.escape(v) + r'\s*straipsnis', txt)]
        print(f"  variant {v!r} heading hits: {len(hits)}")
        for h in hits[:1]:
            print('   ', txt[max(0, h - 60):h + 200].replace('\n', ' '))
    if part:
        # find article heading then look for "<part>. " markers nearby
        m = re.search(re.escape(key) + r'\s*straipsnis|' + re.escape(base) + sup.get(suf, '') + r'\s*straipsnis', txt)
        if m:
            seg = txt[m.start():m.start() + 2500]
            markers = re.findall(r'(?<![\d.])(\d{1,2})\.\s+[A-ZĄČĘĖĮŠŲŪŽ]', seg)
            print(f"  part markers after heading: {markers[:12]} (looking for {part})")
