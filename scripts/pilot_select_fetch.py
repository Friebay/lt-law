import json, re, random, os, urllib.request, time
BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAMPLE9_DOKNR = {'VIII-1864','VIII-1968','IX-785','IX-743','XII-2603','XII-1869','VIII-1029','I-1628','I-1534'}
rows = []
codes = []
base = []
for line in open(os.path.join(BASE, 'tar_index.jsonl'), encoding='utf-8'):
    r = json.loads(line)
    if r.get('galioj_busena') != 'galioja': continue
    t = r.get('pavadinimas') or ''
    dok = (r.get('atv_dok_nr') or '').strip()
    if dok in SAMPLE9_DOKNR: continue
    low = t.lower()
    if 'straipsnių pakeitimo' in low or 'straipsnio pakeitimo' in low or low.rstrip().endswith('pakeitimo įstatymas'):
        continue
    if 'papildymo įstatymas' in low or 'papildymo ir' in low:
        continue
    if r.get('rusis') == 'Įstatymas' and 'patvirtinimo' in low and 'kodeks' in low:
        codes.append(r); continue
    if r.get('rusis') == 'Kodeksas':
        codes.append(r); continue
    if r.get('rusis') == 'Įstatymas' and 'patvirtinimo' not in low and dok:
        base.append(r)

print(f'remaining codes/approval-code acts: {len(codes)}')
for r in codes: print('  CODE', r.get('atv_dok_nr'), r.get('rusis'), '|', (r.get('pavadinimas') or '')[:110], '|', r.get('dokumento_id'))
print(f'base laws pool: {len(base)}')
random.seed(42)
picked = random.sample(base, 100)
sel = {'codes': codes, 'random100': picked}
json.dump(sel, open(os.path.join(BASE, 'pilot_selection.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('random100 dok_nrs:', ', '.join((r.get('atv_dok_nr') or '?') for r in picked[:15]), '...')

OUT = os.path.join(BASE, 'pilot'); os.makedirs(OUT, exist_ok=True)
def get(url, timeout=120):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=timeout).read()

def fetch_one(r, tag):
    did = r.get('dokumento_id')
    dok = re.sub(r'[^A-Za-z0-9-]+', '_', (r.get('atv_dok_nr') or did))
    dst = os.path.join(OUT, f'{tag}_{dok}.docx')
    if os.path.exists(dst) and os.path.getsize(dst) > 5000:
        return dst, True
    page = get(f'https://www.e-tar.lt/portal/lt/legalAct/{did}/asr').decode('utf-8', 'replace')
    eds = sorted(set(re.findall(rf'actualedition/{re.escape(did)}/([A-Za-z0-9_-]+)/', page)))
    if not eds:
        eds = sorted(set(re.findall(r'actualedition/[^/]+/([A-Za-z0-9_-]+)/', page)))
    if not eds: raise RuntimeError('no edition id')
    data = get(f'https://e-tar.lt/rs/actualedition/{did}/{eds[0]}/format/MSO2010_DOCX/', timeout=180)
    open(dst, 'wb').write(data)
    return dst, False

t0 = time.time(); ok = fail = 0
for tag, lst in [('code', codes), ('rand', picked)]:
    for i, r in enumerate(lst):
        try:
            dst, cached = fetch_one(r, tag)
            ok += 1
            print(f'[{tag} {i+1}/{len(lst)}] OK {r.get("atv_dok_nr")} cached={cached} elapsed={time.time()-t0:.0f}s', flush=True)
        except Exception as e:
            fail += 1
            print(f'[{tag} {i+1}/{len(lst)}] FAIL {r.get("atv_dok_nr")} {r.get("dokumento_id")} :: {e}', flush=True)
print(f'DONE ok={ok} fail={fail} elapsed={time.time()-t0:.0f}s')
