import json, os, re, time, urllib.request
import os
B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEMP = os.path.join(B, 'batch1_docx')
os.makedirs(TEMP, exist_ok=True)
# import parse_docx from extract_corpus (head only)
src = open(os.path.join(B, 'scripts', 'extract_corpus.py'), encoding='utf-8').read().split("def work(")[0]
ns = {'__file__': os.path.join(B, 'scripts', 'extract_corpus.py')}; exec(src, ns)
parse_docx = ns['parse_docx']

def get(url, timeout=180):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=timeout).read()

suv = json.load(open(os.path.join(B, 'suvestine_targets.json'), encoding='utf-8'))
groups = json.load(open(os.path.join(B, 'data', 'batch1_groups.json'), encoding='utf-8'))
cand = json.load(open(os.path.join(B, 'data', 'candidate_targets.json'), encoding='utf-8'))

def load_citing(act):
    p = os.path.join(B, 'extracted_corpus', act + '.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None

def fetch_edition_docx(did, suvid):
    fn = f"{did}_{suvid}.docx".replace('/', '_')
    path = os.path.join(TEMP, fn)
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        return path
    data = get(f'https://e-tar.lt/rs/actualedition/{did}/{suvid}/format/MSO2010_DOCX/')
    if data[:2] != b'PK':
        raise RuntimeError(f'not docx {len(data)}')
    open(path, 'wb').write(data)
    time.sleep(0.2)
    return path

verdicts = []
for g in groups:
    rec = dict(g)
    ctx = (g['ctxs'][0] if g['ctxs'] else '')
    # context-class heuristics (checked first, DOCX still fetched for article-level groups)
    ctx_low = ctx.lower()
    if 'vizų kodekso' in ctx_low:
        rec['verdict'] = 'wrong_target_eu_visa_code'
    elif 'pripažinti netekus' in ctx_low or 'pripažinti netekusi' in ctx_low:
        rec['verdict'] = 'repealer_context'
    elif 'įsigalioja' in ctx_low and ('išskyrus' in ctx_low or 'įsigalioja 20' in ctx_low):
        rec['verdict'] = 'entry_into_force_list'
    elif 'pakeitimo ir papildymo įstatymo' in ctx_low or 'pakeitimo įstatymo' in ctx_low:
        rec['verdict'] = 'bibliography_title_internal'
    else:
        rec['verdict'] = None  # DOCX check below
    # same-law creation heuristic
    A = load_citing(g['act'])
    created = False
    if A:
        alltext = '\n'.join(a['norm_text'] for a in A['articles'])
        for k in g['keys']:
            if re.search(r'[Pp]apildyti[^\n]{0,140}' + re.escape(k) + r'(?![\d\-])', alltext):
                created = True
    rec['same_law_created'] = created
    # DOCX edition check
    did = g.get('target_did') or cand.get(g['target_dok'])
    ed = None
    for e in suv.get(did, []):
        if e.get('from') == g.get('edition_from'):
            ed = e; break
    rec['suvestines_id'] = ed.get('suvestines_id') if ed else None
    if ed and rec.get('verdict') is None:
        try:
            path = fetch_edition_docx(did, ed['suvestines_id'])
            P = parse_docx(path)
            arts = {a['key']: a for a in P['articles']}
            rec['docx_articles'] = len(P['articles'])
            missing = [k for k in g['keys'] if k not in arts]
            rec['docx_missing_keys'] = missing
            ph = [k for k in g['keys'] if k in arts and arts[k].get('placeholder')]
            rec['docx_placeholder_keys'] = ph
            if missing:
                rec['verdict'] = 'genuine_absent_docx'
            elif ph:
                # placeholder in edition: repeal_date <= ref?
                rec['verdict'] = 'genuine_repealed_docx'
            else:
                # present live: part check
                part_ok = True
                if g.get('part'):
                    for k in g['keys']:
                        if g['part'] not in arts[k].get('parts', {}) and g['part'].split('-')[0] not in arts[k].get('parts', {}):
                            part_ok = False
                rec['verdict'] = 'extraction_artefact_present_in_docx' if part_ok else 'genuine_part_absent_docx'
        except Exception as ex:
            rec['verdict'] = f'docx_fetch_fail: {ex}'
    elif rec.get('verdict') is None:
        rec['verdict'] = 'no_edition_found'
    verdicts.append(rec)
    print(f"{rec['verdict']:38s} | {g['act']} art{g['from_article']} -> {g['target_dok']} {g['keys']} part={g.get('part')} created={created} | {ctx[:110]}")

json.dump(verdicts, open(os.path.join(B, 'data', 'batch1_verdicts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print('\nverdict counts:', Counter(v['verdict'] for v in verdicts))
print('wrote batch1_verdicts.json')
