import json, re, os, urllib.request, time
BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sel = json.load(open(os.path.join(BASE, 'pilot_selection.json'), encoding='utf-8'))
OUT = os.path.join(BASE, 'pilot'); os.makedirs(OUT, exist_ok=True)
def get(url, timeout=120):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=timeout).read()
t0 = time.time(); ok = fail = 0
for tag, lst in [('code', sel['codes']), ('rand', sel['random100'])]:
    for r in lst:
        did = r.get('dokumento_id')
        dok = re.sub(r'[^A-Za-z0-9-]+', '_', (r.get('atv_dok_nr') or did))
        dst = os.path.join(OUT, f'{tag}_{dok}.docx')
        if os.path.exists(dst) and os.path.getsize(dst) > 5000:
            continue
        try:
            data = get(f'https://e-tar.lt/rs/legalact/{did}/format/MSO2010_DOCX/', timeout=180)
            if data[:2] != b'PK':
                raise RuntimeError(f'not docx: {data[:40]}')
            open(dst, 'wb').write(data); ok += 1
            print(f'OK {tag} {r.get("atv_dok_nr")} bytes={len(data)} elapsed={time.time()-t0:.0f}s', flush=True)
        except Exception as e:
            fail += 1
            print(f'FAIL {tag} {r.get("atv_dok_nr")} {did} :: {e}', flush=True)
print(f'DONE fallback ok={ok} fail={fail} elapsed={time.time()-t0:.0f}s')
