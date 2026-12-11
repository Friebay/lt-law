"""Batch 7: raw document.xml text search for '26-1 straipsnis' in VIII-1835
DOCXs (2009 adoption edition cache + current corpus DOCX), bypassing parser."""
import json, os, re, zipfile
import xml.etree.ElementTree as ET

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m

def raw_text(path):
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read('word/document.xml'))
    return ' '.join(t for t in root.itertext() if t and t.strip())

bv = json.load(open(os.path.join(B, 'data', 'batch2_verdicts.json'), encoding='utf-8'))['rows']
r = next(x for x in bv if x['act'] == 'XI-564' and x['target_dok'] == 'VIII-1835')
paths = {
    '2009 adoption edition': os.path.join(B, 'batch1_docx', f"{r['target_did']}_{r.get('suvestines_id')}.docx".replace('/', '_')),
    'current corpus_docx': os.path.join(B, 'corpus_docx', man['VIII-1835']['fname']),
}
for label, path in paths.items():
    print(f"\n{label}: {path} exists={os.path.exists(path)}")
    if not os.path.exists(path):
        continue
    txt = raw_text(path)
    print('  raw chars:', len(txt), "occurrences '26-1':", txt.count('26-1'), "'26-2':", txt.count('26-2'))
    for m in list(re.finditer(r'26-1', txt))[:4]:
        print('   ...', txt[max(0, m.start() - 100):m.start() + 120].replace('\n', ' '), '...')
