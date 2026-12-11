"""Batch 8 VIII-1835 timeline round 2: manifest ABĪ acts 2009-10 & XV-386/XV-849
dates; next suvestine edition raw search; current DOCX dash-variant headings."""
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
for dok in ['XV-386', 'XV-849', 'XI-564']:
    r = man.get(dok) or {}
    print(dok, '| priimtas:', r.get('priimtas'), '| isigalioja:', r.get('isigalioja'), '|', (r.get('pavadinimas') or '')[:160])
print('\nmanifest ABĪ-amending acts 2009-2010 mentioning 26-1:')
for dok, r in man.items():
    t = r.get('pavadinimas') or ''
    if 'akcinių bendrovių įstatymo' in t.lower() and '26-1' in t and (r.get('priimtas') or '')[:4] in ('2009', '2010'):
        print(' ', dok, r.get('priimtas'), t[:170])

suv = json.load(open(find('suvestine_targets.json'), encoding='utf-8'))
did = man['VIII-1835']['dokumento_id']
eds = suv[did]
dec_ed = [e for e in eds if '2009-12' <= (e.get('from') or '')[:7] <= '2010-02']
print('\neditions 2009-12..2010-02:', [((e.get('from') or '')[:10], e.get('suvestines_id')) for e in dec_ed])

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

for e in dec_ed:
    txt = raw_text(fetch(e['suvestines_id']))
    print(f"edition {(e.get('from') or '')[:10]} suvid={e.get('suvestines_id')}: '26-1'={txt.count('26-1')} '26-2'={txt.count('26-2')}")

cur = raw_text(os.path.join(BASE, 'corpus_docx', man['VIII-1835']['fname']))
for pat in ['26–1', '26—1', '26¹', '26-1 straipsnis', '26\u20131']:
    print(f"current DOCX pattern {pat!r}: {cur.count(pat)}")
m = re.search(r'26-1\s*straipsnis', cur)
print('current heading ctx:', (cur[max(0, m.start() - 120):m.start() + 200] if m else 'NO HEADING MATCH'))
