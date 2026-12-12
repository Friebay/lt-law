"""Stream data.gov.lt Suvestine CSV, keep provision tables for candidate target acts.

For each needed dokumento_id (data/candidate_targets.json: dok_nr -> dokumento_id),
extract per edition (galioja_nuo/galioja_iki): article keys, repealed-placeholder
flags+dates, part numbers. Texts are discarded. Output: suvestine_targets.json.
Full stream may take ~1-2h at ~4 MB/s; progress printed every 200k rows.
"""
import csv, html, io, json, os, re, sys, time, urllib.request
csv.field_size_limit(sys.maxsize)

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
URL = 'https://get.data.gov.lt/datasets/gov/lrsk/teises_aktai/Suvestine/:format/csv'
OUT = os.path.join(BASE, 'suvestine_targets.json')

SUP_LIT = {'⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9'}
def html_to_text(h):
    if not h: return ''
    h = re.sub(r'<sup[^>]*>(.*?)</sup>', r'-\1', h, flags=re.I | re.S)
    # literal Unicode superscript digits fused to a preceding digit (26¹ -> 26-1)
    h = re.sub(r'(\d)([⁰¹²³⁴⁵⁶⁷⁸⁹]+)', lambda m: m.group(1) + '-' + ''.join(SUP_LIT[c] for c in m.group(2)), h)
    h = re.sub(r'<(br|/p|/div|/tr)[^>]*>', '\n', h, flags=re.I)
    h = re.sub(r'<[^>]+>', '', h)
    return html.unescape(h)

HEAD_RE = re.compile(r'(?m)^\s*(\d+(?:\.\d+)?(?:-\d+)?)\s+straipsnis\b')
PART_RE = re.compile(r'(?m)^\s*(\d+(?:-\d+)?)\.\s+\S')
REPEAL_RE = re.compile(r'Neteko galios nuo\s+(\d{4}-\d{2}-\d{2})')

def provision_table(html_text):
    text = html_to_text(html_text)
    heads = [(m.start(), m.group(1)) for m in HEAD_RE.finditer(text)]
    arts = {}
    for i, (pos, key) in enumerate(heads):
        if key in arts:  # historical redaction duplicate: keep first (current in edition)
            continue
        end = heads[i+1][0] if i + 1 < len(heads) else len(text)
        seg = text[pos:end]
        rm = REPEAL_RE.search(seg[:600])
        parts = []
        exp = 1
        for pm in PART_RE.finditer(seg):
            p = pm.group(1)
            if p == str(exp) or p.split('-')[0] == str(exp):
                parts.append(p)
                if '-' not in p: exp += 1
        arts[key] = {'placeholder': bool(rm), 'repeal_date': rm.group(1) if rm else None, 'parts': parts}
    return arts

def main():
    targets = json.load(open(os.path.join(BASE, 'data', 'candidate_targets.json'), encoding='utf-8'))
    wanted = set(targets.values())
    print(f'targets: {len(wanted)} dokumento_id', flush=True)
    req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
    t0 = time.time(); n = 0; found = 0
    result = {}
    with urllib.request.urlopen(req, timeout=300) as r, \
         io.TextIOWrapper(r, encoding='utf-8', newline='') as fh:
        reader = csv.DictReader(fh)
        print('fields:', reader.fieldnames, flush=True)
        for row in reader:
            n += 1
            did = row.get('dokumento_id')
            if did in wanted:
                try:
                    arts = provision_table(row.get('tekstas_lt') or '')
                except Exception as e:
                    print('parse fail', did, row.get('galioja_nuo'), e, flush=True)
                    arts = {}
                result.setdefault(did, []).append({
                    'from': row.get('galioja_nuo'), 'to': row.get('galioja_iki'),
                    'suvestines_id': row.get('suvestines_id'), 'articles': arts})
                found += 1
                if found % 50 == 0:
                    print(f'  found {found} editions, rows={n} elapsed={time.time()-t0:.0f}s', flush=True)
            if n % 200000 == 0:
                print(f'  rows={n} found={found} elapsed={time.time()-t0:.0f}s', flush=True)
            if found >= 20000:
                print('safety stop at 20000 editions', flush=True); break
    for did in result:
        result[did].sort(key=lambda e: e['from'] or '')
    json.dump(result, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'DONE rows={n} editions={found} acts={len(result)} elapsed={time.time()-t0:.0f}s -> {OUT}', flush=True)

if __name__ == '__main__':
    main()
