"""Resumable polite fetcher for corpus DOCX (current edition via asr, legalact fallback).

Usage:
  python scripts/fetch_corpus.py --category base [--limit N] [--workers 4]
Skips files already present (>5000 bytes). Appends to fetch_log.jsonl (data root).
Edition pick: first actualedition id in asr page document order (Suvestinė header);
header date range logged. Fallback: /rs/legalact/<id>/format/MSO2010_DOCX/.
"""
import argparse, hashlib, json, os, re, threading, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def find(rel):
    for cand in [os.path.join(BASE, rel), os.path.join(os.path.dirname(BASE), rel)]:
        if os.path.exists(cand): return cand
    return os.path.join(BASE, rel)

MANIFEST = find(os.path.join('data', 'corpus_manifest.jsonl'))
OUTDIR = os.path.join(BASE, 'corpus_docx')
LOG = os.path.join(BASE, 'fetch_log.jsonl')
_log_lock = threading.Lock()
_counter_lock = threading.Lock()
_done = 0; _ok = 0; _fail = 0; _cached = 0
T0 = time.time()

def get(url, timeout=180):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=timeout).read()

def log(rec):
    with _log_lock:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')

def fetch_one(row):
    global _done, _ok, _fail, _cached
    dok, did, fname = row['dok_nr'], row['dokumento_id'], row['fname']
    dst = os.path.join(OUTDIR, fname)
    if os.path.exists(dst) and os.path.getsize(dst) > 5000:
        with _counter_lock: _cached += 1; _done += 1
        return 'cached'
    err = None
    for attempt in range(3):
        try:
            time.sleep(0.15)
            source, ed_date = None, None
            try:
                page = get(f'https://www.e-tar.lt/portal/lt/legalAct/{did}/asr').decode('utf-8', 'replace')
                m = re.search(rf'actualedition/{re.escape(did)}/([A-Za-z0-9_-]+)/', page)
                if not m:
                    m = re.search(r'actualedition/[^/]+/([A-Za-z0-9_-]+)/', page)
                dm = re.search(r'Suvestinė redakcija \((\d{4}-\d{2}-\d{2})', page)
                if dm: ed_date = dm.group(1)
                if not m: raise RuntimeError('no actualedition id on asr page')
                data = get(f'https://e-tar.lt/rs/actualedition/{did}/{m.group(1)}/format/MSO2010_DOCX/')
                source = f'actualedition/{m.group(1)}'
            except Exception as e1:
                data = get(f'https://e-tar.lt/rs/legalact/{did}/format/MSO2010_DOCX/')
                source = 'legalact'
            if data[:2] != b'PK':
                raise RuntimeError(f'not docx ({len(data)} bytes): {data[:40]!r}')
            open(dst, 'wb').write(data)
            log({'dok_nr': dok, 'dokumento_id': did, 'fname': fname, 'status': 'ok', 'source': source,
                 'edition_from': ed_date, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()[:16],
                 'ts': time.strftime('%Y-%m-%dT%H:%M:%S')})
            with _counter_lock: _ok += 1; _done += 1
            return 'ok'
        except urllib.error.HTTPError as e:
            err = f'HTTP {e.code} {e.reason}'
            if e.code in (404, 410): break
            time.sleep(2 * (attempt + 1))
        except Exception as e:
            err = str(e)
            time.sleep(2 * (attempt + 1))
    log({'dok_nr': dok, 'dokumento_id': did, 'fname': fname, 'status': 'fail', 'error': err,
         'ts': time.strftime('%Y-%m-%dT%H:%M:%S')})
    with _counter_lock: _fail += 1; _done += 1
    return 'fail'

def main():
    global _done
    ap = argparse.ArgumentParser()
    ap.add_argument('--category', default='base', choices=['base', 'amending', 'all'])
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=4)
    args = ap.parse_args()
    os.makedirs(OUTDIR, exist_ok=True)
    rows = [json.loads(l) for l in open(MANIFEST, encoding='utf-8') if l.strip()]
    if args.category != 'all':
        rows = [r for r in rows if r['category'] == args.category]
    if args.limit: rows = rows[:args.limit]
    print(f'fetching {len(rows)} acts (category={args.category}, workers={args.workers}) -> {OUTDIR}', flush=True)
    done_log = set()
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(fetch_one, r): r for r in rows}
        for fut in as_completed(futs):
            fut.result()
            if _done % 50 == 0:
                el = time.time() - T0
                print(f'  progress {_done}/{len(rows)} ok={_ok} fail={_fail} cached={_cached} '
                      f'elapsed={el:.0f}s rate={_done/max(el,1)*60:.1f}/min eta={(len(rows)-_done)/max(_done/max(el,1),1e-9)/60:.1f}min', flush=True)
    print(f'DONE ok={_ok} fail={_fail} cached={_cached} total={len(rows)} elapsed={time.time()-T0:.0f}s', flush=True)

if __name__ == '__main__':
    main()
