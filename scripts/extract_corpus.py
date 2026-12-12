"""Extract corpus DOCX -> extracted_corpus/<fname>.json (streaming, per-file).

Generalises pilot parse_pilot: articles with placeholder/repeal_date, parts with
points/repeal_date, suvestine marker, guards (paras, duplicate headings).
Paragraph texts are discarded after extraction (only norm_text kept per article).
Usage: python scripts/extract_corpus.py [--workers 4] [--limit N]
"""
import argparse, json, os, re, time, zipfile
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor, as_completed

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_epath = os.path.join(BASE, 'scripts', 'extractor.py')
if not os.path.exists(_epath):
    _epath = os.path.join(os.path.dirname(BASE), 'lt-law-repo', 'scripts', 'extractor.py')
src = open(_epath, encoding='utf-8').read().split("if __name__ == '__main__':")[0]
ns = {'__file__': _epath}; exec(src, ns)
heading_key = ns['heading_key']; display = ns['display']; plain = ns['plain']
FOOT = ns['FOOTNOTE_STARTERS']; W = ns['W']; NS = ns['NS']

DOCX_DIR = os.path.join(BASE, 'corpus_docx')
OUT_DIR = os.path.join(BASE, 'extracted_corpus')
MANIFEST = os.path.join(BASE, 'data', 'corpus_manifest.jsonl')
FETCH_LOG = os.path.join(BASE, 'fetch_log.jsonl')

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

def parse_docx(path):
    paras = read_paras_path(path)
    texts = [plain(r) for r in paras]
    suv = None
    for t in texts[:8]:
        m = re.search(r'Suvestinė redakcija nuo (\d{4}-\d{2}-\d{2})', t)
        if m: suv = m.group(1); break
    code_start = 0
    for i, t in enumerate(texts):
        if re.match(r'(?i)^PATVIRTINT(AS|A)\b', t) and 'įstatymu' in ' '.join(texts[i:i+4]):
            code_start = i; break
    annex_at = len(paras)
    for i in range(code_start, len(paras)):
        if re.fullmatch(r'(?i)\d*\s*PRIEDAS', texts[i].strip()) or (i > code_start + 50 and re.fullmatch(r'(?i)pakeitimai\s*:', texts[i].strip())) or re.match(r'^\d+\.\s+Lietuvos Respublikos Seimas, Įstatymas Nr\.', texts[i]):
            annex_at = i; break
    heads = []
    for i in range(code_start, annex_at):
        k = heading_key(paras[i])
        if k: heads.append((i, k))
    hist_idx = set()
    for j, (hi, k) in enumerate(heads):
        if j and re.match(r'^\d+(?:\.\d+)?(?:\s*\(\d+\)|\s+\d+)?\s*straipsnio redakcija nuo', texts[hi-1] if hi else ''):
            hist_idx.add(j)
    articles = []
    for j, (hi, k) in enumerate(heads):
        if j in hist_idx: continue
        nxt = heads[j+1][0] if j + 1 < len(heads) else annex_at
        repeal_date = 0
        m = re.search(r'Neteko galios nuo (\d{4})-(\d{2})-(\d{2})', display(paras[hi]))
        placeholder = bool(m) or (hi + 1 < nxt and bool(re.match(r'(?i)^\s*neteko galios', texts[hi+1])))
        if m: repeal_date = int(m.group(1)) * 10000 + int(m.group(2)) * 100 + int(m.group(3))
        parts = {}; cur = None; norm = []
        in_foot = False
        for pi in range(hi + 1, nxt):
            t = texts[pi]
            if re.match(r'^\d+(?:\.\d+)?(?:\s*\(\d+\)|\s+\d+)?\s*straipsnio redakcija nuo', t): break
            d = display(paras[pi])
            if t.lower().startswith(FOOT) or re.match(r'(?i)^straipsnio\s+(?:dalies\s+|punkto\s+)?pakeitimai\s*:', t):
                in_foot = True; continue
            pm = re.match(r'^\*?(\d+(?:-\d+)?)\s*\.\s', d)
            if in_foot and not pm and not re.match(r'^\d+\)\s', d):
                continue
            in_foot = False
            norm.append(d)
            if pm:
                cur = pm.group(1)
                ent = parts.setdefault(cur, {'points': set(), 'repeal_date': 0})
                rm = re.search(r'Neteko galios nuo (\d{4})-(\d{2})-(\d{2})', d[:60])
                if rm: ent['repeal_date'] = int(rm.group(1)) * 10000 + int(rm.group(2)) * 100 + int(rm.group(3))
                continue
            qm = re.match(r'^(\d+)\)\s', d)
            if qm and cur is not None: parts[cur]['points'].add(int(qm.group(1)))
        nt = re.sub(r'\s+', ' ', ' '.join(norm))
        nt = re.sub(r'(\d)\.\s+(\d)', r'\1.\2', nt); nt = re.sub(r'(\d)\s+\.(\d)', r'\1.\2', nt)
        articles.append({'key': k, 'placeholder': placeholder, 'repeal_date': repeal_date,
                         'parts': {kk: {'points': sorted(v['points']), 'repeal_date': v['repeal_date']} for kk, v in parts.items()},
                         'norm_text': nt})
    return {'suvestine_from': suv, 'articles': articles, 'paras': len(paras),
            'dup_headings': len(heads) - len({k for _, k in heads})}

def work(task):
    row, source_by_fname = task
    fname = row['fname']
    dst = os.path.join(OUT_DIR, fname[:-5] + '.json')
    if os.path.exists(dst): return (fname, 'cached', 0)
    path = os.path.join(DOCX_DIR, fname)
    if not os.path.exists(path): return (fname, 'missing_docx', 0)
    try:
        P = parse_docx(path)
    except Exception as e:
        return (fname, f'parse_fail: {e}', 0)
    rec = {'dok_nr': row['dok_nr'], 'dokumento_id': row['dokumento_id'], 'rusis': row['rusis'],
           'title': row['pavadinimas'], 'category': row['category'], 'fname': fname,
           'source': source_by_fname.get(fname), 'priimtas': row.get('priimtas'),
           'isigalioja': row.get('isigalioja'),
           'suvestine_from': P['suvestine_from'], 'paras': P['paras'], 'dup_headings': P['dup_headings'],
           'articles': P['articles']}
    json.dump(rec, open(dst, 'w', encoding='utf-8'), ensure_ascii=False)
    return (fname, 'ok', len(P['articles']))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--category', default='base', choices=['base', 'amending', 'all'])
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = [json.loads(l) for l in open(MANIFEST, encoding='utf-8') if l.strip()]
    if args.category != 'all':
        rows = [r for r in rows if r['category'] == args.category]
    if args.limit: rows = rows[:args.limit]
    source_by_fname = {}
    if os.path.exists(FETCH_LOG):
        for l in open(FETCH_LOG, encoding='utf-8'):
            try:
                r = json.loads(l)
                if r.get('status') == 'ok': source_by_fname[r['fname']] = r.get('source')
            except Exception: pass
    tasks = [(r, source_by_fname) for r in rows]
    t0 = time.time(); ok = cached = fail = 0; total_art = 0; done = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(work, t) for t in tasks]
        for fut in as_completed(futs):
            fname, status, nart = fut.result()
            done += 1
            if status == 'ok': ok += 1; total_art += nart
            elif status == 'cached': cached += 1
            else:
                fail += 1
                if fail <= 10: print('FAIL', fname, status, flush=True)
            if done % 200 == 0:
                print(f'  extracted {done}/{len(tasks)} ok={ok} cached={cached} fail={fail} elapsed={time.time()-t0:.0f}s', flush=True)
    print(f'DONE ok={ok} cached={cached} fail={fail} total={len(tasks)} articles(ok)={total_art} elapsed={time.time()-t0:.0f}s')

if __name__ == '__main__':
    main()
