"""Provision-at-date recheck for prov-level candidate rows.

For each |prov_ flag row in corpus_results.json / amending_results.json, look up the
target act's Suvestinė edition valid at the citing act's reference date
(suvestine_from or priimtas) in suvestine_targets.json and classify:
  temporal_artefact_exists_at_date | genuine_absent_at_date |
  genuine_repealed_before_date | genuine_part_absent_at_date | decimal_artefact |
  no_edition_at_date | no_target_table
Output: temporal_results.json (full) + data/temporal_summary.json (counts + genuine list).
"""
import json, os, re
from collections import Counter

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def is_flag(r):
    if r['result'].startswith(('ok_', 'resolved_', 'eu', 'konst')):
        return ('|prov_' in r['result'] or '|sample9prov_' in r['result']) and not r['result'].endswith('prov_ok')
    return True

def d10(s):
    return (s or '')[:10] or None

def main():
    suv = json.load(open(os.path.join(BASE, 'suvestine_targets.json'), encoding='utf-8'))
    cand2id = json.load(open(os.path.join(BASE, 'data', 'candidate_targets.json'), encoding='utf-8'))
    man = {}
    for l in open(os.path.join(BASE, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
        m = json.loads(l); man[m['dok_nr']] = m
    # decimal-numbering acts: any edition key containing '.'
    decimal_acts = set()
    for did, eds in suv.items():
        for e in eds:
            if any('.' in k for k in e['articles']):
                decimal_acts.add(did); break
    rows_out = []
    counts = Counter()
    for fn, kind in [('amending_results.json', 'amending'), ('corpus_results.json', 'base')]:
        path = os.path.join(BASE, fn)
        if not os.path.exists(path): continue
        d = json.load(open(path, encoding='utf-8'))
        for r in d['results']:
            if not is_flag(r): continue
            if '|prov_' not in r['result'] and '|sample9prov_' not in r['result']: continue
            tr = r.get('target_row') or {}
            tdok = tr.get('dok_nr')
            did = cand2id.get(tdok)
            citing_dok = r.get('dok_nr')
            mrow = man.get(citing_dok) or {}
            ref_date = d10(r.get('source_suvestine')) or d10(mrow.get('priimtas')) or d10(mrow.get('isigalioja'))
            rec = {'source_file': kind, 'act': r['act'], 'dok_nr': citing_dok, 'from_article': r['from_article'],
                   'result': r['result'], 'keys': r['keys'], 'part': r.get('part'),
                   'target_dok': tdok, 'target_did': did, 'ref_date': ref_date, 'ctx': (r.get('ctx') or '')[:160]}
            # G11 decimal-point artefact: decimal key but target act never uses decimal numbering
            if did and did not in decimal_acts and any(re.fullmatch(r'\d+\.\d+', k) for k in r['keys']):
                rec['temporal_class'] = 'decimal_artefact'
                rows_out.append(rec); counts['decimal_artefact'] += 1; continue
            eds = suv.get(did) if did else None
            if not eds:
                rec['temporal_class'] = 'no_target_table'
                rows_out.append(rec); counts['no_target_table'] += 1; continue
            ed = None
            for e in eds:
                f, t = d10(e.get('from')), d10(e.get('to'))
                if ref_date and (not f or f <= ref_date) and (not t or ref_date <= t):
                    ed = e; break
            if ed is None or not ed.get('articles'):
                rec['temporal_class'] = 'extraction_empty_edition'
                rows_out.append(rec); counts['extraction_empty_edition'] += 1; continue
            rec['edition_from'] = ed.get('from'); rec['edition_to'] = ed.get('to')
            cls = None
            for k in r['keys']:
                a = ed['articles'].get(k)
                if a is None:
                    cls = ('genuine_part_absent_at_date' if (r.get('part') and k in ed['articles']) else 'genuine_absent_at_date')
                    break
                if a.get('placeholder'):
                    # batch5 DOCX evidence (25 groups): suvestine marks the whole
                    # article placeholder when e.g. part 1 was repealed, while the
                    # cited part is live in the edition DOCX. If the cited part is
                    # listed, do not classify as repealed-before-date.
                    if r.get('part') and (r['part'] in a.get('parts', []) or r['part'].split('-')[0] in a.get('parts', [])):
                        continue
                    rd = a.get('repeal_date') or ''
                    if ref_date and rd and rd <= ref_date:
                        cls = 'genuine_repealed_before_date'; rec['repeal_date'] = rd; break
                    cls = 'temporal_artefact_exists_at_date'; break
                if r.get('part'):
                    base_part = r['part'].split('-')[0]
                    if r['part'] not in a.get('parts', []) and base_part not in a.get('parts', []):
                        cls = 'genuine_part_absent_at_date'; break
            rec['temporal_class'] = cls or 'temporal_artefact_exists_at_date'
            rows_out.append(rec); counts[rec['temporal_class']] += 1
    genuine = [r for r in rows_out if r['temporal_class'].startswith('genuine')]
    summary = {
        'candidate_rows': len(rows_out),
        'counts': dict(counts),
        'genuine_by_target': {k: c for k, c in Counter(r['target_dok'] for r in genuine).most_common(20)},
        'genuine_by_source': dict(Counter(r['source_file'] for r in genuine)),
        'genuine_sample': genuine[:200],
    }
    json.dump({'rows': rows_out}, open(os.path.join(BASE, 'temporal_results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(summary, open(os.path.join(BASE, 'data', 'temporal_summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('candidate rows:', len(rows_out))
    for k, c in counts.most_common(): print(f'  {k}: {c}')
    print(f"genuine total: {len(genuine)}")
    print('wrote temporal_results.json + data/temporal_summary.json')

if __name__ == '__main__':
    main()
