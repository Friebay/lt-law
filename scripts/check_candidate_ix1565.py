"""Hour 0-1: resolve IX-1565 candidate (SILumos -> Energetikos 16-1).

Fetches current edition of Energetikos istatymas IX-884 (TAR.44235B485568)
via asr/actualedition (fallback legalact), plus repealed predecessor I-828
(TAR.8F9A7A777267) via legalact. Checks whether article 16-1 exists /
is a repealed placeholder in IX-884, and re-extracts the citing
paragraphs (arts 30, 34) from the pilot IX-1565 DOCX.

Note: HANDOFF.md previously named IX-1589 -- that dok_nr is an unrelated
ratification law. Correct current act is IX-884.
"""
import json, re, os, sys, urllib.request, zipfile
import xml.etree.ElementTree as ET

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FORMATS = os.path.join(BASE, 'formats'); os.makedirs(FORMATS, exist_ok=True)
OUT_DOCX = os.path.join(FORMATS, 'IX884.docx')
OLD_DOCX = os.path.join(FORMATS, 'I828.docx')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_epath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extractor.py')
src = open(_epath, encoding='utf-8').read().split("if __name__ == '__main__':")[0]
ns = {'__file__': _epath}; exec(src, ns)
heading_key = ns['heading_key']; display = ns['display']; plain = ns['plain']
W = ns['W']; NS = ns['NS']

def get(url, timeout=180):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=timeout).read()

def fetch_current(did, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 5000:
        print('cached', dst); return 'cached'
    try:
        page = get(f'https://www.e-tar.lt/portal/lt/legalAct/{did}/asr').decode('utf-8', 'replace')
        eds = sorted(set(re.findall(rf'actualedition/{re.escape(did)}/([A-Za-z0-9_-]+)/', page)))
        if not eds:
            eds = sorted(set(re.findall(r'actualedition/[^/]+/([A-Za-z0-9_-]+)/', page)))
        if not eds: raise RuntimeError('no edition id on asr page')
        data = get(f'https://e-tar.lt/rs/actualedition/{did}/{eds[0]}/format/MSO2010_DOCX/')
        open(dst, 'wb').write(data)
        print(f'actualedition {did} ed={eds[0]} bytes={len(data)} -> {dst}')
        return f'actualedition/{eds[0]}'
    except Exception as e:
        print(f'actualedition fail for {did}: {e}; legalact fallback')
        data = get(f'https://e-tar.lt/rs/legalact/{did}/format/MSO2010_DOCX/')
        open(dst, 'wb').write(data)
        print(f'legalact {did} bytes={len(data)} -> {dst}')
        return 'legalact'

def read_paras_path(path):
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read('word/document.xml'))
    paras = []
    for p in root.iter(W + 'p'):
        runs = []
        for r in p.iter(W + 'r'):
            sup = r.find('.//w:vertAlign', NS)
            is_sup = sup is not None and sup.get(W + 'val') == 'superscript'
            pieces = []
            for ch in r:
                tag = ch.tag.rsplit('}', 1)[-1]
                if tag == 't': pieces.append(ch.text or '')
                elif tag == 'sym':
                    try:
                        c = chr(int(ch.get(W + 'char', '20AC'), 16))
                        pieces.append('–' if c == '\uf02d' else c)
                    except Exception: pass
                elif tag in ('tab', 'br'): pieces.append(' ')
            txt = ''.join(pieces)
            if txt: runs.append((txt, is_sup))
        if runs: paras.append(runs)
    return paras

def article_headings(path):
    paras = read_paras_path(path)
    texts = [plain(r) for r in paras]
    suv = None
    for t in texts[:8]:
        m = re.search(r'Suvestinė redakcija nuo [^\n]{0,60}', t)
        if m: suv = m.group(0); break
    heads = []  # (para_idx, key, heading_text)
    for i, r in enumerate(paras):
        k = heading_key(r)
        if k: heads.append((i, k, display(r)))
    return paras, texts, suv, heads

def article_segment(paras, texts, heads, wanted_key):
    for j, (hi, k, htxt) in enumerate(heads):
        if k == wanted_key:
            nxt = heads[j + 1][0] if j + 1 < len(heads) else len(paras)
            seg = [display(paras[i]) for i in range(hi, min(nxt, hi + 40))]
            return htxt, seg
    return None, []

def main():
    result = {}
    # --- target: IX-884 current ---
    how = fetch_current('TAR.44235B485568', OUT_DOCX)
    result['ix884_fetch'] = how
    paras, texts, suv, heads = article_headings(OUT_DOCX)
    result['ix884_suvestine'] = suv
    result['ix884_paras'] = len(paras)
    result['ix884_article_count'] = len(heads)
    keys = [k for _, k, _ in heads]
    result['ix884_has_16_1'] = '16-1' in keys
    result['ix884_has_16'] = '16' in keys
    result['ix884_keys_around_16'] = [k for k in keys if re.match(r'^(14|15|16|17|18)(-|$)', k)]
    htxt, seg = article_segment(paras, texts, heads, '16-1')
    result['ix884_16_1_heading'] = htxt
    result['ix884_16_1_segment'] = seg[:8]
    # also any 16-1 mention anywhere (repealed placeholder may be excluded as historical?)
    mentions = [t for t in texts if '16-1 straipsnis' in t or '16¹ straipsnis' in t or re.search(r'16\s*\(\s*1\s*\)\s*straipsnis', t)]
    result['ix884_16_1_mentions'] = mentions[:10]
    h16, seg16 = article_segment(paras, texts, heads, '16')
    result['ix884_16_heading'] = h16
    result['ix884_16_first_paras'] = seg16[:4]

    # --- predecessor I-828 (legalact original) ---
    if not (os.path.exists(OLD_DOCX) and os.path.getsize(OLD_DOCX) > 5000):
        data = get('https://e-tar.lt/rs/legalact/TAR.8F9A7A777267/format/MSO2010_DOCX/')
        open(OLD_DOCX, 'wb').write(data)
        print(f'I-828 legalact bytes={len(data)}')
    else:
        print('cached', OLD_DOCX)
    try:
        p2, t2, suv2, heads2 = article_headings(OLD_DOCX)
        keys2 = [k for _, k, _ in heads2]
        result['i828_article_count'] = len(heads2)
        result['i828_has_16_1'] = '16-1' in keys2
        result['i828_keys_around_16'] = [k for k in keys2 if re.match(r'^(14|15|16|17|18)(-|$)', k)]
    except Exception as e:
        result['i828_error'] = str(e)

    # --- citing act IX-1565 from pilot DOCX ---
    citing = None
    for cand in [os.path.join(BASE, 'pilot', 'rand_IX-1565.docx'),
                 os.path.join(os.path.dirname(BASE), 'pilot', 'rand_IX-1565.docx')]:
        if os.path.exists(cand): citing = cand; break
    if citing is None: citing = os.path.join(BASE, 'pilot', 'rand_IX-1565.docx')
    result['ix1565_docx_path'] = citing
    if os.path.exists(citing):
        pc, tc, suv_c, headsc = article_headings(citing)
        result['ix1565_suvestine'] = suv_c
        for ak in ('30', '34'):
            h, segc = article_segment(pc, tc, headsc, ak)
            hits = [s for s in segc if '16-1' in s or '16¹' in s or 'energetikos įstatymo' in s.lower()]
            result[f'ix1565_art{ak}_heading'] = h
            result[f'ix1565_art{ak}_energetikos_paras'] = hits
    else:
        result['ix1565_docx'] = 'missing pilot/rand_IX-1565.docx'

    # verdict
    if result.get('ix884_has_16_1'):
        seg_txt = ' '.join(result.get('ix884_16_1_segment') or [])
        result['verdict'] = 'IX-884 art 16-1 EXISTS; check placeholder flag in segment: ' + ('REPEALED placeholder' if re.search(r'neteko galios', seg_txt.lower()) else 'live article')
        result['candidate_status'] = 'live_or_placeholder_see_segment'
    else:
        result['verdict'] = 'IX-884 art 16-1 ABSENT from current edition headings'
        result['candidate_status'] = 'missing_in_current'

    out = os.path.join(BASE, 'data', 'candidate_ix1565_check.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(result, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(result, ensure_ascii=False, indent=1)[:6000])
    print('\nwrote', out)

if __name__ == '__main__':
    main()
