"""Batch 7 ABĮ checks: XI-564 all '26-1' contexts; fetch I-528 earliest
edition DOCX and count articles/keys; XV-386 title."""
import json, os, re, time, urllib.request

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = open(os.path.join(B, 'scripts', 'extract_corpus.py'), encoding='utf-8').read().split("def work(")[0]
ns = {'__file__': os.path.join(B, 'scripts', 'extract_corpus.py')}
exec(src, ns)
parse_docx = ns['parse_docx']

man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m
print('XV-386 title:', man.get('XV-386', {}).get('pavadinimas', '')[:220])

A = json.load(open(os.path.join(B, 'extracted_corpus', 'XI-564.json'), encoding='utf-8'))
for a in A.get('articles', []):
    txt = a.get('norm_text') or ''
    for m in re.finditer(r'26-1', txt):
        print(f"XI-564 a{a['key']}: ...{txt[max(0, m.start()-140):m.start()+140].replace(chr(10), ' ')}...")

def fetch(did, suvid):
    fn = f"{did}_{suvid}.docx".replace('/', '_')
    path = os.path.join(B, 'batch1_docx', fn)
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        return path
    req = urllib.request.Request(f'https://e-tar.lt/rs/actualedition/{did}/{suvid}/format/MSO2010_DOCX/',
                                  headers={'User-Agent': 'Mozilla/5.0'})
    data = urllib.request.urlopen(req, timeout=180).read()
    open(path, 'wb').write(data)
    time.sleep(0.3)
    return path

suv = json.load(open(os.path.join(B, 'suvestine_targets.json'), encoding='utf-8'))
did = man['I-528']['dokumento_id']
eds = suv[did]
print('\nI-528 earliest editions:', [(e.get('from'), e.get('suvestines_id')) for e in eds[:3]])
for e in eds[:2]:
    P = parse_docx(fetch(did, e['suvestines_id']))
    ks = [a['key'] for a in P['articles']]
    print(f"edition {e.get('from')}: articles={len(ks)} has66={'66' in ks} has72={'72' in ks} has78={'78' in ks} has80={'80' in ks} last={ks[-5:]}")
