"""Batch 6 spot checks: (1) cached adoption DOCX raw-heading search for
genuine_absent_docx operative rows; (2) I-1143 final-provision sentences;
(3) I-446 operative rows titles/context."""
import json, os, re, zipfile
import xml.etree.ElementTree as ET

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
bv = json.load(open(os.path.join(B, 'data', 'batch2_verdicts.json'), encoding='utf-8'))['rows']
man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m

def docx_paras(path):
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read('word/document.xml'))
    return [''.join((n.text or '') for n in p.iter(ns['w'] + 't')).strip()
            for p in root.iter(ns['w'] + 'p')]

SPECS = [  # (citing, target, key)
    ('IX-120', 'I-528', '78'), ('XI-564', 'VIII-1835', '26-1'),
    ('IX-611', 'I-1001', '7'), ('XI-528', 'I-549', '14'),
    ('IX-2217', 'IX-1892', '11'), ('IX-564', 'VIII-1316', '69'),
    ('IX-1389', 'IX-948', '8'), ('IX-923', 'VIII-866', '4'),
]
for act, target, key in SPECS:
    rs = [r for r in bv if r['act'] == act and r['target_dok'] == target]
    if not rs:
        print(f'no rows {act}->{target}')
        continue
    r = rs[0]
    did, suvid = r['target_did'], r.get('suvestines_id')
    path = os.path.join(B, 'batch1_docx', f"{did}_{suvid}.docx".replace('/', '_'))
    print(f"\n{act} -> {target} key={key} verdict={r['doc_verdict']} did={did} suvid={suvid} exists={os.path.exists(path)}")
    if os.path.exists(path):
        paras = docx_paras(path)
        hits = [p for p in paras if re.search(re.escape(key) + r'\s*(?:-|–)?\s*straipsnis', p)]
        print(f"  paras={len(paras)} heading hits for '{key} straipsnis': {len(hits)}")
        for h in hits[:3]:
            print('   HIT:', h[:170])
        # also any paragraph starting with the key number
        starts = [p for p in paras if re.match(re.escape(key) + r'[\.\s]', p)][:3]
        for s in starts:
            print('   START:', s[:170])

print('\n=== I-1143 genuine_repealed_docx full sentences ===')
cache = {}
for r in [x for x in bv if x['target_dok'] == 'I-1143' and x['doc_verdict'] == 'genuine_repealed_docx']:
    act = r['act']
    if act not in cache:
        p = os.path.join(B, 'extracted_corpus', act + '.json')
        cache[act] = {a['key']: a for a in json.load(open(p, encoding='utf-8')).get('articles', [])}
    txt = (cache[act].get(str(r['from_article']), {}).get('norm_text') or '').replace('\n', ' ')
    i = txt.find('16-2 straipsnio')
    print(f"\n{act} a{r['from_article']} title: {(man.get(act) or {}).get('pavadinimas', '')[:120]}")
    print(' ', txt[max(0, i - 350):i + 350])

print('\n=== I-446 operative genuine rows ===')
for r in [x for x in bv if x['target_dok'] == 'I-446' and x['doc_verdict'].startswith('genuine')]:
    print(f"{r['act']} a{r['from_article']} {r['keys']} p{r['part']} adopt={r.get('adopt_date')} instr={r.get('operative_instruction')} | {(r.get('ctx') or '')[:150]}")
    print(f"   title: {(man.get(r['act']) or {}).get('pavadinimas', '')[:150]}")
