"""Batch 2 DOCX verification of triage survivors.

Groups survivors by (target_did, adoption edition suvestines_id), fetches edition
DOCX via actualedition, parses provision tables, reclassifies:
  extraction_artefact_docx | genuine_repealed_docx | genuine_absent_docx |
  genuine_part_absent_docx | unnumbered_convention_docx | docx_fetch_fail
Output: data/batch2_verdicts.json + printed genuine list.
"""
import json, os, time, urllib.request
from collections import Counter, defaultdict

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEMP = os.path.join(BASE, 'batch1_docx'); os.makedirs(TEMP, exist_ok=True)
src = open(os.path.join(BASE, 'scripts', 'extract_corpus.py'), encoding='utf-8').read().split("def work(")[0]
ns = {'__file__': os.path.join(BASE, 'scripts', 'extract_corpus.py')}; exec(src, ns)
parse_docx = ns['parse_docx']

def get(url, timeout=180):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=timeout).read()

def fetch_edition(did, suvid):
    fn = f"{did}_{suvid}.docx".replace('/', '_')
    path = os.path.join(TEMP, fn)
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        return path
    data = get(f'https://e-tar.lt/rs/actualedition/{did}/{suvid}/format/MSO2010_DOCX/')
    if data[:2] != b'PK': raise RuntimeError(f'not docx {len(data)}')
    open(path, 'wb').write(data)
    time.sleep(0.15)
    return path

def main():
    suv = json.load(open(os.path.join(BASE, 'suvestine_targets.json'), encoding='utf-8'))
    triage = json.load(open(os.path.join(BASE, 'data', 'batch2_triage.json'), encoding='utf-8'))['rows']
    survivors = [r for r in triage if r['triage'].startswith('survivor')]
    print('survivors:', len(survivors))
    # edition lookup per row: edition chosen at adoption (stored edition_from may be from temporal run; recompute by adopt_date)
    def edition_for(did, adopt):
        eds = suv.get(did) or []
        chosen = None
        for e in eds:
            f, t = (e.get('from') or '')[:10], (e.get('to') or '')[:10]
            if adopt and (not f or f <= adopt) and (not t or adopt <= t):
                chosen = e
        return chosen
    groups = defaultdict(list)
    for r in survivors:
        ed = edition_for(r.get('target_did'), r.get('adopt_date'))
        r['_suvid'] = ed.get('suvestines_id') if ed else None
        r['_edfrom'] = ed.get('from') if ed else None
        groups[(r.get('target_did'), r['_suvid'])].append(r)
    print('distinct editions to fetch:', len(groups))
    verdicts = []
    for (did, suvid), grows in groups.items():
        arts = None; err = None
        if suvid:
            try:
                P = parse_docx(fetch_edition(did, suvid))
                arts = {a['key']: a for a in P['articles']}
            except Exception as e:
                err = str(e)
        for r in grows:
            rec = {k: v for k, v in r.items() if not k.startswith('_')}
            rec['suvestines_id'] = suvid
            if arts is None:
                rec['doc_verdict'] = 'docx_fetch_fail' if suvid else 'no_edition'
                rec['doc_error'] = err
                verdicts.append(rec); continue
            missing = [k for k in r['keys'] if k not in arts]
            rec['docx_missing'] = missing
            if missing:
                rec['doc_verdict'] = 'genuine_absent_docx'
            elif any(arts[k].get('placeholder') for k in r['keys']):
                rec['doc_verdict'] = 'genuine_repealed_docx'
            elif r.get('part'):
                a = arts.get(r['keys'][0]) if r['keys'] else None
                if a is not None and not a.get('parts'):
                    rec['doc_verdict'] = 'unnumbered_convention_docx'
                elif a is not None and r['part'] not in a.get('parts', {}) and r['part'].split('-')[0] not in a.get('parts', {}):
                    rec['doc_verdict'] = 'genuine_part_absent_docx'
                else:
                    rec['doc_verdict'] = 'extraction_artefact_docx'
            else:
                rec['doc_verdict'] = 'extraction_artefact_docx'
            verdicts.append(rec)
    counts = Counter(v['doc_verdict'] for v in verdicts)
    print('doc verdicts:', dict(counts))
    gen = [v for v in verdicts if v['doc_verdict'].startswith('genuine')]
    gen.sort(key=lambda r: (r.get('target_dok') or '', r.get('act') or ''))
    print(f'\ngenuine_docx rows: {len(gen)}; by target top:')
    for k, c in Counter(v['target_dok'] for v in gen).most_common(15): print(f'  {k}: {c}')
    print('\nfirst 50 genuine:')
    for v in gen[:50]:
        print(f"  {v['doc_verdict']} | {v['act']} art{v['from_article']} -> {v['target_dok']} {v['keys']} part={v.get('part')} adopt={v.get('adopt_date')} created={v.get('same_law_created')} | {(v.get('ctx') or '')[:120]}")
    json.dump({'rows': verdicts, 'counts': dict(counts)}, open(os.path.join(BASE, 'data', 'batch2_verdicts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\nwrote data/batch2_verdicts.json')

if __name__ == '__main__':
    main()
