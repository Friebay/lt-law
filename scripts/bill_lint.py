"""Bill-linting demo (Workstream D): run tiers 1-2 (mechanical + temporal)
on a Seimas draft bill DOCX, reusing corpus resolver machinery.

Input (official): XVP-1818(2) "Planuojamos ūkinės veiklos poveikio aplinkai
vertinimo įstatymo Nr. I-1495 1, 2, 3, 5, 7, 8 straipsnių, 1 ir 2 priedų
pakeitimo įstatymo projektas", registered 2026-11-12, status Registruotas.
DOCX fetched 2026-12-12 from e-seimas:
  https://e-seimas.lrs.lt/rs/legalact/TAP/00eef630de9511f1a41b93970e21a366/format/MSO2010_DOCX/
  -> bill_xvp1818.docx (repo root, gitignored like other fetched DOCXs).

Tier 1: reference extraction + classifier v2 + TAR-index resolution +
provision existence vs current corpus/sample-9 tables (resolve_corpus logic).
Tier 2: temporal provision-at-date vs suvestine edition tables at the draft
registration date (temporal_recheck logic incl. batch-5 placeholder-part fix),
where a suvestine table exists for the target.
Output: data/bill_lint_xvp1818.json. Demo only: flags are candidates for human
review, NOT verified errors (no hand-verification against edition DOCX).
"""
import json, os, re
from collections import Counter

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def find(rel):
    for cand in [os.path.join(BASE, rel), os.path.join(os.path.dirname(BASE), rel)]:
        if os.path.exists(cand):
            return cand
    return os.path.join(BASE, rel)

import argparse
_ap = argparse.ArgumentParser()
_ap.add_argument('--docx', required=True)
_ap.add_argument('--regnr', required=True)
_ap.add_argument('--title', required=True)
_ap.add_argument('--ref-date', required=True, help='registration/variant date YYYY-MM-DD')
_ap.add_argument('--out', required=True)
_ap.add_argument('--guid', default='')
_args = _ap.parse_args()
TITLE = _args.title
REF_DATE_ISO = _args.ref_date
DOCX = _args.docx
REGNR = _args.regnr

# --- load resolver machinery (resolve_corpus head: occurrences, check_provision,
# amending_target_row, TarIndex, identifiers, classify_at, ACTS9/sample9 names) ---
_rcpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resolve_corpus.py')
_rcsrc = open(_rcpath, encoding='utf-8').read().split("\ndef main():")[0]
ns = {'__file__': _rcpath}
exec(_rcsrc, ns)
occurrences = ns['occurrences']; check_provision = ns['check_provision']
amending_target_row = ns['amending_target_row']; TarIndex = ns['TarIndex']
identifiers = ns['identifiers']; parse_date = ns['parse_date']
classify_at = ns['classify_at']; ACTS9 = ns['ACTS9'] if 'ACTS9' in ns else ns.get('ACTS', [])
PART_RE = ns['PART_RE']; POINT_RE = ns['POINT_RE']

_ecpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extract_corpus.py')
_ecsrc = open(_ecpath, encoding='utf-8').read().split("def work(")[0]
ens = {'__file__': _ecpath}
exec(_ecsrc, ens)
parse_docx = ens['parse_docx']
sentence_start = ens.get('sentence_start') or ns.get('sentence_start')
if sentence_start is None:
    def sentence_start(s, pos):
        return max(s.rfind('. ', 0, pos), s.rfind('.\n', 0, pos)) + 1

idx = TarIndex(find('tar_index.jsonl'))
sample9, sample9_by_dok = {}, {}
for a in ACTS9:
    p = find(os.path.join('extracted_v1', a + '.json'))
    if not os.path.exists(p):
        continue
    d = json.load(open(p, encoding='utf-8'))
    sample9[a] = {x['key']: x for x in d['articles']}
    row = idx.by_id.get(d.get('tar_id'))
    if row:
        sample9_by_dok[(row.get('atv_dok_nr') or '').strip()] = a

man_by_dok = {}
for l in open(os.path.join(BASE, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man_by_dok[(m.get('dok_nr') or '').strip()] = m

_tables = {}
def target_table(tdok):
    if tdok in _tables:
        return _tables[tdok]
    out = None
    if tdok in sample9_by_dok:
        out = (sample9[sample9_by_dok[tdok]], 'sample9prov')
    elif tdok in man_by_dok:
        fn = tdok + '.json'  # extracted_corpus files are named by dok_nr
        p = os.path.join(BASE, 'extracted_corpus', fn)
        if os.path.exists(p):
            d = json.load(open(p, encoding='utf-8'))
            out = ({x['key']: x for x in d['articles']}, 'prov')
    _tables[tdok] = out
    return out

suv = {}
try:
    suv = json.load(open(find('suvestine_targets.json'), encoding='utf-8'))
except Exception:
    suv = {}

def temporal_class(tdid, keys, part, ref_date):
    """temporal_recheck core logic (incl. batch-5 placeholder-part fix)."""
    eds = suv.get(tdid) if tdid else None
    if not eds:
        return 'no_target_table'
    ed = None
    for e in eds:
        f, t = (e.get('from') or '')[:10], (e.get('to') or '')[:10]
        if ref_date and (not f or f <= ref_date) and (not t or ref_date <= t):
            ed = e
            break
    if ed is None or not ed.get('articles'):
        return 'extraction_empty_edition'
    for k in keys:
        a = ed['articles'].get(k)
        if a is None:
            return 'genuine_part_absent_at_date' if (part and k in ed['articles']) else 'genuine_absent_at_date'
        if a.get('placeholder'):
            if part and (part in a.get('parts', []) or part.split('-')[0] in a.get('parts', [])):
                continue
            rd = a.get('repeal_date') or ''
            if ref_date and rd and rd <= ref_date:
                return 'genuine_repealed_before_date'
            return 'temporal_artefact_exists_at_date'
        if part:
            base_part = part.split('-')[0]
            if part not in a.get('parts', []) and base_part not in a.get('parts', []):
                return 'genuine_part_absent_at_date'
    return 'temporal_artefact_exists_at_date'

def main():
    P = parse_docx(DOCX)
    arts_list = P['articles']
    arts = {a['key']: a for a in arts_list}
    ref_date = parse_date(REF_DATE_ISO)
    trow, thow = amending_target_row(idx, TITLE, arts_list, ref_date)
    print(f'draft articles parsed: {len(arts_list)}')
    print(f'amending target: {(trow or {}).get("atv_dok_nr")} via {thow}')
    cctx = {'self_is_code': 'kodeks' in TITLE.lower(),
            'amending_target': (trow.get('atv_dok_nr') if trow else 'UNRESOLVED')}
    results = []
    for a in arts_list:
        s = a['norm_text']
        for st, en, kind, keys in occurrences(s):
            target = classify_at(s, st, REGNR, cctx)
            pm = PART_RE.match(s, en)
            part = f"{pm.group(1)}-{pm.group(2)}" if pm and pm.group(2) else (pm.group(1) if pm else None)
            pts = []
            ptm = POINT_RE.match(s, en + (pm.end() - en if pm else 0)) if pm else POINT_RE.match(s, en)
            if ptm:
                pts = [ptm.group(1)]
            seg = s[sentence_start(s, st):st]
            ctx = re.sub(r'\s+', ' ', s[max(0, st - 100):en + 50])
            rec = {'from_article': a['key'], 'kind': kind, 'keys': keys, 'target': target,
                   'part': part, 'points': pts, 'ctx': ctx}
            tdok = None
            if target == REGNR:
                bad = None
                for k in keys:
                    r = check_provision(arts, k, part, pts)
                    if r != 'ok':
                        bad = (k, r)
                        break
                if bad and trow and bad[1] in ('missing', 'part_missing'):
                    rec['target'] = 'TARGET'
                    target = 'TARGET'  # fallthrough below
                else:
                    rec['result'] = f'self_{bad[1]}:{bad[0]}' if bad else 'ok_self'
            if target == 'TARGET':
                if trow is None:
                    rec['result'] = 'amending_target_unresolved'
                    rec['target_how'] = thow
                else:
                    tdok = (trow.get('atv_dok_nr') or '').strip()
                    rec['target_row'] = {'dok_nr': tdok, 'pavadinimas': (trow.get('pavadinimas') or '')[:90], 'how': thow}
                    di = parse_date(trow.get('isigalioja')); dn = parse_date(trow.get('negalioja'))
                    if ref_date and di and ref_date < di:
                        rec['result'] = 'target_not_yet_in_force'
                    elif ref_date and dn and dn <= ref_date:
                        rec['result'] = 'BROKEN_TARGET_repealed'
                    else:
                        rec['result'] = 'resolved_target_in_force'
                    tt = target_table(tdok)
                    if tt is not None:
                        tarts, tkind = tt
                        bad = None
                        for k in keys:
                            r = check_provision(tarts, k, part, pts)
                            if r != 'ok':
                                bad = (k, r)
                                break
                        rec['result'] += f'|{tkind}_{bad[1]}:{bad[0]}' if bad else f'|{tkind}_ok'
                    _tdid = (man_by_dok.get(tdok) or {}).get('dokumento_id') or trow.get('dokumento_id')
                    rec['temporal'] = temporal_class(_tdid, keys, part, REF_DATE_ISO) if trow else None
            elif target in sample9:
                bad = None
                for k in keys:
                    r = check_provision(sample9[target], k, part, pts)
                    if r != 'ok':
                        bad = (k, r)
                        break
                rec['result'] = f'sample9_{bad[1]}:{bad[0]}' if bad else 'ok_sample9'
            elif target == 'KONST':
                ok = all(1 <= int(re.match(r'\d+', k).group(0)) <= 148 for k in keys if re.match(r'\d+', k))
                rec['result'] = 'ok_constitution' if ok else 'broken_constitution'
            elif target == 'EU':
                rec['result'] = 'eu_external'
            elif target == 'OTHERLAW':
                dok, quoted, phrase = identifiers(seg)
                row, how = idx.lookup(dok, quoted, phrase, ref_date=ref_date)
                if row is None:
                    rec['result'] = 'unresolved_otherlaw'
                    rec['identifiers'] = {'dok_nr': dok, 'quoted': quoted, 'phrase': phrase}
                else:
                    tdok = (row.get('atv_dok_nr') or '').strip()
                    rec['target_row'] = {'dok_nr': tdok, 'pavadinimas': (row.get('pavadinimas') or '')[:90], 'how': how}
                    di = parse_date(row.get('isigalioja')); dn = parse_date(row.get('negalioja'))
                    if ref_date and di and ref_date < di:
                        rec['result'] = 'other_not_yet_in_force'
                    elif ref_date and dn and dn <= ref_date:
                        rec['result'] = 'BROKEN_ACT_repealed'
                    else:
                        rec['result'] = 'resolved_otherlaw_in_force'
                    tt = target_table(tdok)
                    if tt is not None:
                        tarts, tkind = tt
                        bad = None
                        for k in keys:
                            r = check_provision(tarts, k, part, pts)
                            if r != 'ok':
                                bad = (k, r)
                                break
                        rec['result'] += f'|{tkind}_{bad[1]}:{bad[0]}' if bad else f'|{tkind}_ok'
                    rec['temporal'] = temporal_class(row.get('dokumento_id'), keys, part, REF_DATE_ISO)
            else:
                rec.setdefault('result', f'classified_{target}')
            results.append(rec)
    def is_flag(r):
        if str(r.get('temporal', '')).startswith('genuine_'):
            return True  # tier-2 flag (even if tier-1 act-level resolution passed)
        res = r.get('result', '')
        if res.startswith(('ok_', 'resolved_', 'eu', 'konst')):
            return ('|prov_' in res and not res.endswith('prov_ok'))
        return not res.startswith(('ok_self', 'ok_sample9', 'ok_constitution'))
    flags = [r for r in results if is_flag(r)]
    counts = Counter(r.get('result', '?').split(':')[0] for r in results)
    out = {'bill': REGNR, 'title': TITLE, 'ref_date': REF_DATE_ISO,
           'source_url': f'https://e-seimas.lrs.lt/rs/legalact/TAP/{_args.guid}/format/MSO2010_DOCX/' if _args.guid else '',
           'amending_target': {'dok_nr': (trow or {}).get('atv_dok_nr'), 'how': thow} if trow else thow,
           'articles_parsed': len(arts_list), 'refs': len(results),
           'counts_prefix': dict(counts), 'flag_count': len(flags),
           'temporal_counts': dict(Counter(r.get('temporal') for r in results if r.get('temporal'))),
           'results': results}
    json.dump(out, open(os.path.join(BASE, 'data', _args.out), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f"refs={len(results)} flags={len(flags)}")
    for k, c in counts.most_common():
        print(f'  {k}: {c}')
    print('temporal:', out['temporal_counts'])
    for r in flags:
        print('FLAG', r.get('result'), '| art', r['from_article'], '->', r['target'], r['keys'], 'part', r.get('part'), '|', r['ctx'][:160])
    print('wrote data/' + _args.out)

if __name__ == '__main__':
    main()
