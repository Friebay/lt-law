"""Batch 8: VIII-1835 arts 26-1/26-2 timeline.
1) suvestine edition valid at XI-564 adoption (2009-12-15): suvid + article keys around 26.
2) raw text search '26-1 straipsnis'/'26-2 straipsnis' headings in that edition DOCX (fetch if needed).
3) XV-849 + XV-386 extracted texts: creation patterns for 26-1/26-2.
4) current VIII-1835 corpus DOCX raw heading contexts."""
import json, os, re, time, urllib.request, zipfile
import xml.etree.ElementTree as ET

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def find(rel):
    for cand in [os.path.join(BASE, rel), os.path.join(os.path.dirname(BASE), rel)]:
        if os.path.exists(cand):
            return cand
    return os.path.join(BASE, rel)

man = {}
for l in open(os.path.join(BASE, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m
suv = json.load(open(find('suvestine_targets.json'), encoding='utf-8'))
did = man['VIII-1835']['dokumento_id']
eds = suv[did]
target_date = '2009-12-15'
ed = None
for e in eds:
    f, t = (e.get('from') or '')[:10], (e.get('to') or '9999-12-31')[:10]
    if f <= target_date < t:
        ed = e
        break
print('edition valid 2009-12-15:', ed.get('from'), ed.get('to'), ed.get('suvestines_id'))
print('keys near 26:', sorted([k for k in ed.get('articles', {}) if k.split('-')[0].isdigit() and 24 <= int(k.split('-')[0]) <= 28]))

def fetch(suvid):
    fn = f"{did}_{suvid}.docx".replace('/', '_')
    path = os.path.join(BASE, 'batch1_docx', fn)
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        return path
    req = urllib.request.Request(f'https://e-tar.lt/rs/actualedition/{did}/{suvid}/format/MSO2010_DOCX/',
                                  headers={'User-Agent': 'Mozilla/5.0'})
    data = urllib.request.urlopen(req, timeout=180).read()
    open(path, 'wb').write(data)
    time.sleep(0.3)
    return path

def raw_text(path):
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read('word/document.xml'))
    return ' '.join(t for t in root.itertext() if t and t.strip())

p = fetch(ed['suvestines_id'])
txt = raw_text(p)
print(f"\n2009 edition raw: chars={len(txt)} '26-1'={txt.count('26-1')} '26-2'={txt.count('26-2')}")
for m in list(re.finditer(r'26-[12] straipsnis', txt))[:5]:
    print('  HIT:', txt[max(0, m.start() - 90):m.start() + 140])

for act in ['XV-849', 'XV-386', 'XI-564']:
    fn = os.path.join(BASE, 'extracted_corpus', act + '.json')
    print(f"\n{act} title: {(man.get(act) or {}).get('pavadinimas', '')[:160]}")
    if not os.path.exists(fn):
        print('  no extraction')
        continue
    A = json.load(open(fn, encoding='utf-8'))
    full = '\n'.join(a.get('norm_text') or '' for a in A.get('articles', []))
    print(f"  '26-1' occurrences: {full.count('26-1')}, '26-2': {full.count('26-2')}")
    for pat in [r'Papildyti[^\n]{0,100}26-[12]', r'26-[12] straipsniu', r'Pakeisti 26-[12] straipsn']:
        ms = re.findall(pat, full)
        print(f"  pattern {pat!r}: {len(ms)}")

cur = os.path.join(BASE, 'corpus_docx', man['VIII-1835']['fname'])
txt = raw_text(cur)
print(f"\ncurrent corpus DOCX: '26-1 straipsnis'={txt.count('26-1 straipsnis')} '26-2 straipsnis'={txt.count('26-2 straipsnis')}")
for m in list(re.finditer(r'26-[12] straipsnis', txt))[:6]:
    print('  HIT:', txt[max(0, m.start() - 110):m.start() + 170].replace('\n', ' '))
