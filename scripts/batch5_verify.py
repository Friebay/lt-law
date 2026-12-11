"""Batch 5 Q1 DOCX verification: fetch edition DOCX valid at adoption date
(suvestines_id from data/batch5_groups.json) for the 'Pakeisti' instruction
candidate groups, parse, report article presence / placeholder / parts.
Cache: batch5_docx/. Output appended to data/batch5_verdicts.json (manual
verdicts merged later by scripts/batch5_report.py)."""
import json, os, time, urllib.request

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEMP = os.path.join(B, 'batch5_docx')
os.makedirs(TEMP, exist_ok=True)
src = open(os.path.join(B, 'scripts', 'extract_corpus.py'), encoding='utf-8').read().split("def work(")[0]
ns = {'__file__': os.path.join(B, 'scripts', 'extract_corpus.py')}
exec(src, ns)
parse_docx = ns['parse_docx']

def get(url, timeout=180):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=timeout).read()

# candidate groups needing the DOCX check (act, target_dok)
CANDIDATES = [
    ('XI-216', 'VIII-1099'), ('XII-1296', 'I-172'), ('XII-2302', 'VIII-1641'),
    ('XIII-149', 'IX-1904'), ('XIII-1972', 'VIII-1904'), ('XIII-219', 'IX-2206'),
    ('XIII-2670', 'I-1593'), ('XIII-3023', 'IX-994'), ('XIII-3025', 'I-1175'),
    ('XIII-939', 'VIII-1904'), ('XIV-3023', 'XI-2000'),
    # round 2: same_law_created heuristic false positives (part-supplement /
    # 'Pakeisti' instructions on possibly live parts) + XII-2489 transitional
    ('XI-1347', 'VIII-1099'), ('XI-2077', 'I-172'), ('XII-2137', 'VIII-1904'),
    ('XIII-1481', 'VIII-1904'), ('XIII-2661', 'VIII-1897'), ('XIII-3412', 'IX-2206'),
    ('XIII-382', 'IX-2206'), ('XIV-1277', 'IX-2206'), ('XIV-816', 'IX-2206'),
    ('XIV-2729', 'I-1593'), ('XII-2489', 'VIII-723'),
]

def fetch_edition_docx(did, suvid):
    fn = f"{did}_{suvid}.docx".replace('/', '_')
    path = os.path.join(TEMP, fn)
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        return path
    data = get(f'https://e-tar.lt/rs/actualedition/{did}/{suvid}/format/MSO2010_DOCX/')
    if data[:2] != b'PK':
        raise RuntimeError(f'not docx {len(data)}')
    open(path, 'wb').write(data)
    time.sleep(0.3)
    return path

groups = json.load(open(os.path.join(B, 'data', 'batch5_groups.json'), encoding='utf-8'))
cand = [g for g in groups if (g['act'], g['target_dok']) in CANDIDATES]
print('candidate groups:', len(cand))
out = []
for g in cand:
    rec = {'act': g['act'], 'target_dok': g['target_dok'], 'keys': g['keys'], 'part': g['part'],
           'adopt_date': g['adopt_date'], 'suvestines_id': g.get('suvestines_id')}
    try:
        path = fetch_edition_docx(g['target_did'], g['suvestines_id'])
        P = parse_docx(path)
        arts = {a['key']: a for a in P['articles']}
        info = {}
        for k in g['keys']:
            a = arts.get(k)
            info[k] = ({'placeholder': bool(a.get('placeholder')),
                        'repeal_date': a.get('repeal_date'),
                        'parts': sorted(a.get('parts', {}).keys()),
                        'text_head': (a.get('norm_text') or '')[:160]} if a else {'absent': True})
        rec['docx'] = info
        rec['docx_articles'] = len(P['articles'])
    except Exception as ex:
        rec['error'] = str(ex)
    out.append(rec)
    print(f"{g['act']} -> {g['target_dok']} {g['keys']} p{g['part']}: {rec.get('docx') or rec.get('error')}")

json.dump(out, open(os.path.join(B, 'data', 'batch5_docx_checks.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('wrote data/batch5_docx_checks.json')
