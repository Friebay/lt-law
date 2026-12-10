"""Stream data.gov.lt Dokumentas CSV; keep metadata columns only (drop tekstas_lt).
Output: tar_index.jsonl (one act per line) + progress to stdout.
"""
import urllib.request, csv, io, json, time, sys
csv.field_size_limit(sys.maxsize)
URL = 'https://get.data.gov.lt/datasets/gov/lrsk/teises_aktai/Dokumentas/:format/csv'
OUT = os.path.join(os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'tar_index.jsonl')
req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
t0 = time.time()
with urllib.request.urlopen(req, timeout=300) as r, open(OUT, 'w', encoding='utf-8') as fh:
    text = io.TextIOWrapper(r, encoding='utf-8', newline='')
    reader = csv.DictReader(text)
    print('FIELDS:', reader.fieldnames, flush=True)
    n = 0; kept = 0
    for row in reader:
        n += 1
        row.pop('tekstas_lt', None)
        fh.write(json.dumps(row, ensure_ascii=False) + '\n')
        kept += 1
        if n % 20000 == 0:
            print(f'rows={n} elapsed={time.time()-t0:.0f}s', flush=True)
    print(f'DONE rows={n} kept={kept} elapsed={time.time()-t0:.0f}s', flush=True)
