"""Resolve references across the extracted base corpus (classifier v2).

Self refs -> own provision table; sample-9 code refs -> extracted_v1 tables;
other-law refs -> TAR index (temporal, ref_date) + provision check when the
target act is in the corpus/sample9. Amending acts excluded in base run.
Output: corpus_results.json (BASE, gitignored) + printed summary + candidate rows.
"""
import argparse, json, os, re, time
from collections import Counter

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def find(rel):
    for cand in [os.path.join(BASE, rel), os.path.join(os.path.dirname(BASE), rel)]:
        if os.path.exists(cand): return cand
    return os.path.join(BASE, rel)

_epath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extractor.py')
src = open(_epath, encoding='utf-8').read().split("if __name__ == '__main__':")[0]
ns = {'__file__': _epath}; exec(src, ns)
classify_at = ns['classify_at']; ACTS9 = ns['ACTS']

_rpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resolver.py')
rsrc = open(_rpath, encoding='utf-8').read().rsplit("\nif __name__", 1)[0]
rns = {'__file__': _rpath}; exec(rsrc, rns)
TarIndex = rns['TarIndex']; identifiers = rns['identifiers']; parse_date = rns['parse_date']; content_stems = rns['content_stems']

def part_regions(nt):
    marks = []; exp = 1
    for m in re.finditer(r'(?<![\d.])(\d{1,2})\s*\.\s+[A-ZĄČĘĖĮŠŲŪŽ]', nt or ''):
        if int(m.group(1)) == exp:
            marks.append((exp, m.start())); exp += 1
    reg = {}
    for i, (pn, st) in enumerate(marks):
        reg[str(pn)] = nt[st: marks[i+1][1] if i + 1 < len(marks) else len(nt)]
    return reg

def points_in(region):
    pts = set(); exp = 1
    for m in re.finditer(r'(?<![\d.])(\d{1,2})\)\s', region):
        if int(m.group(1)) == exp: pts.add(str(exp)); exp += 1
    return pts

def check_provision(tgt_arts, key, part, pts):
    a = tgt_arts.get(key)
    if a is None: return 'missing'
    if a.get('placeholder') or a.get('repealed_placeholder'): return 'repealed_placeholder'
    if part:
        parts = a.get('parts') or {}
        if parts:
            if part not in parts:
                return 'part_missing' if part.split('-')[0] not in parts else 'ok'
            if parts[part].get('repeal_date'): return 'part_repealed'
            if pts:
                have = set(map(str, parts[part].get('points') or []))
                if have and pts[0] not in have: return 'point_missing'
        else:
            ps = set(a.get('parts_para_starts') or [])
            regs = part_regions(a.get('norm_text') or '')
            base = part.split('-')[0]
            if part not in ps and base not in regs and not ps: return 'part_missing'
            if pts:
                region = regs.get(base) or ''
                have = points_in(region) if region else set()
                if have and pts[0] not in have: return 'point_missing'
    return 'ok'

REF_RE = ns['REF_RE']
RANGE_RE = re.compile(r'(?<![\d.])(\d+(?:\.\d+)?)(?:-(\d{1,2}))?\s*[–—\u2010-\u2015\u2212]\s*(\d+(?:\.\d+)?)(?:-(\d{1,2}))?\s+straipsni')
PART_RE = re.compile(r'\s+(\d+)(?:-(\d+))?\s+(?:dalies|dalyje|dalis|dalį)\b')
POINT_RE = re.compile(r'\s+(\d+)\s*punkto\b')
LIST_RE = re.compile(r'(?<![\d.])((?:\d+(?:\.\d+)?(?:-\d{1,2})?\s*,\s*)+(?:ir\s+)?\d+(?:\.\d+)?(?:-\d{1,2})?)\s+straipsni(?:ų|ai|uose|ius)\b')
PAIR_RE = re.compile(r'(?<![\d.])(\d+(?:\.\d+)?(?:-\d{1,2})?)\s+ir\s+(\d+(?:\.\d+)?(?:-\d{1,2})?)\s+straipsni(?:ų|ai|uose)\b')

def occurrences(s):
    occ = []
    for m in RANGE_RE.finditer(s):
        k1 = f"{m.group(1)}-{m.group(2)}" if m.group(2) else m.group(1)
        k2 = f"{m.group(3)}-{m.group(4)}" if m.group(4) else m.group(3)
        occ.append((m.start(), m.end(), 'range', [k1, k2]))
    spans = [(o[0], o[1]) for o in occ]
    sm = list(s)
    for st, en in spans:
        for i in range(st, en): sm[i] = ' '
    sm = ''.join(sm)
    for m in LIST_RE.finditer(sm):
        mems = []
        for part_ in m.group(1).split(','):
            part_ = re.sub(r'^\s*ir\s+', '', part_).strip()
            mm = re.match(r'(\d+(?:\.\d+)?)(?:-(\d{1,2}))?$', part_)
            if mm: mems.append(f"{mm.group(1)}-{mm.group(2)}" if mm.group(2) else mm.group(1))
        if len(mems) >= 2: occ.append((m.start(), m.end(), 'list', mems))
    lspans = [(o[0], o[1]) for o in occ if o[2] in ('list', 'range')]
    for m in PAIR_RE.finditer(sm):
        if any(st <= m.start() < en for st, en in lspans): continue
        occ.append((m.start(), m.end(), 'pair', [m.group(1), m.group(2)])); lspans.append((m.start(), m.end()))
    for m in REF_RE.finditer(sm):
        if any(st <= m.start() < en for st, en in lspans): continue
        occ.append((m.start(), m.end(), 'single', [f"{m.group(1)}-{m.group(2)}" if m.group(2) else m.group(1)]))
    occ.sort()
    return occ

def is_flag(r):
    if r['result'].startswith(('ok_', 'resolved_', 'eu', 'konst')):
        return ('|prov_' in r['result'] and not r['result'].endswith('prov_ok'))
    return True

def is_amending_title(t):
    low = (t or '').lower().strip()
    if low.startswith('dėl ') and 'įgyvendinimo' in low: return False
    return bool(low.endswith('įstatymas') and ('pakeitimo' in low or 'papildymo' in low
                or 'pripažinimo netekusiu galios' in low))

def target_phrase_from_title(t):
    s = (t or '').strip()
    s = re.split(r'\s+Nr\.\s*', s)[0]
    s = re.split(r'\s+\d+(?:-\d+)?(?:\s*,\s*\d+(?:-\d+)?)+\s+', s)[0]
    s = re.split(r'\s+\d+(?:-\d+)?\s+straipsni', s)[0]
    s = re.sub(r'\s*(pakeitimo|papildymo)\s+įstatymas\s*$', '', s, flags=re.I)
    s = re.sub(r'\s*pripažinimo netekusiu galios\s+įstatymas\s*$', '', s, flags=re.I)
    pats = [r'\s+\d+(?:\.\d+)?(?:-\d+)?\s+straipsni\w*$', r'\s+straipsnių\s*$', r'\s+straipsnio\s*$',
            r'\s+straipsnis\s*$', r'\s+dalies\s*$', r'\s+punkto\s*$', r'\s+ir\s*$', r'\s+\d+\s*$', r',\s*$']
    changed = True
    while changed:
        changed = False
        for p in pats:
            s2 = re.sub(p, '', s, flags=re.I)
            if s2 != s: s = s2; changed = True
    return s.strip()

def _amending_target_once(idx, title, articles, ref_date):
    phrase = target_phrase_from_title(title)
    # titles may cite several acts' numbers; prefer non-amending base act with best phrase overlap
    nrs = re.findall(r'\bNr\.\s*([A-ZIVX\d\-]+)', title or '')
    best = None; best_key = None
    for nr in dict.fromkeys(nrs):
        row, how = idx.lookup(nr, None, None, ref_date=ref_date)
        if not row: continue
        penalty = 1 if is_amending_title(row.get('pavadinimas') or '') else 0
        overlap = len(content_stems(phrase) & content_stems(row.get('pavadinimas') or ''))
        key = (penalty, -overlap)
        if best_key is None or key < best_key: best_key = key; best = (row, f'title_nr:{nr}')
    if best: return best
    row, how = idx.lookup(None, None, phrase, ref_date=ref_date)
    if row: return row, f'title:{how}:{phrase[:60]}'
    if articles:
        for a in articles[:8]:
            mm = re.search(r'(?:Pakeisti|Papildyti)\s+(?:Lietuvos Respublikos\s+)?(.+?)\s+(?:įstatymo|kodekso)\b', a.get('norm_text') or '')
            if mm:
                ph = mm.group(1).strip() + ' įstatymas'
                row, how = idx.lookup(None, None, ph, ref_date=ref_date)
                if row: return row, f'docx:{how}:{ph[:60]}'
    return None, f'unresolved phrase={phrase[:80]}'

def amending_target_row(idx, title, articles, ref_date):
    """Resolve ultimate target: chase chained amendments (act amending an amending act)."""
    row, how = _amending_target_once(idx, title, articles, ref_date)
    seen = set()
    for _ in range(2):
        if not row or not is_amending_title(row.get('pavadinimas') or ''):
            break
        dok = (row.get('atv_dok_nr') or '').strip()
        if dok in seen: break
        seen.add(dok)
        row2, how2 = _amending_target_once(idx, row.get('pavadinimas') or '', [], ref_date)
        if not row2 or (row2.get('atv_dok_nr') or '').strip() == dok:
            break
        row, how = row2, f'{how}|via_amending:{dok}'
    return row, how

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--category', default='base', choices=['base', 'amending'])
    args = ap.parse_args()
    t0 = time.time()
    corpus = {}
    cdir = os.path.join(BASE, 'extracted_corpus')
    for fn in sorted(os.listdir(cdir)):
        if fn.endswith('.json'):
            d = json.load(open(os.path.join(cdir, fn), encoding='utf-8'))
            corpus[fn[:-5]] = d
    print(f'corpus acts extracted: {len(corpus)}', flush=True)
    by_dok = {}
    for name, d in corpus.items():
        if d['dok_nr']: by_dok.setdefault(d['dok_nr'], name)
    # sample9
    sample9 = {}; sample9_by_dok = {}
    idx = TarIndex(find('tar_index.jsonl'))
    for a in ACTS9:
        p = find(os.path.join('extracted_v1', a + '.json'))
        if not os.path.exists(p): continue
        d = json.load(open(p, encoding='utf-8'))
        sample9[a] = {x['key']: x for x in d['articles']}
        row = idx.by_id.get(d.get('tar_id'))
        if row: sample9_by_dok[(row.get('atv_dok_nr') or '').strip()] = a
    print('sample9 loaded:', sorted(sample9), 'by dok:', sample9_by_dok, flush=True)
    by_abbr_self = {a: a for a in ACTS9}

    def apply_target(rec, keys, part, pts, trow, thow, ref_date, selfname):
        rec['target_row'] = {'dok_nr': trow.get('atv_dok_nr'), 'pavadinimas': (trow.get('pavadinimas') or '')[:90], 'how': thow}
        di = parse_date(trow.get('isigalioja')); dn = parse_date(trow.get('negalioja'))
        if ref_date and di and ref_date < di: rec['result'] = 'target_not_yet_in_force'
        elif ref_date and dn and dn <= ref_date: rec['result'] = 'BROKEN_TARGET_repealed'
        else: rec['result'] = 'resolved_target_in_force'
        tdok = (trow.get('atv_dok_nr') or '').strip()
        tarts = None; tkind = None
        if tdok in sample9_by_dok:
            tarts = sample9[sample9_by_dok[tdok]]; tkind = 'sample9prov'
        elif tdok in by_dok and by_dok[tdok] != selfname:
            tarts = {x['key']: x for x in corpus[by_dok[tdok]]['articles']}; tkind = 'prov'
        if tarts is not None:
            bad = None
            for k in keys:
                r = check_provision(tarts, k, part, pts)
                if r != 'ok': bad = (k, r); break
            rec['result'] += f'|{tkind}_{bad[1]}:{bad[0]}' if bad else f'|{tkind}_ok'

    results = []; per_act = {}
    todo = [n for n in sorted(corpus) if corpus[n].get('category') == args.category]
    print(f'resolving category={args.category}: {len(todo)} acts', flush=True)
    for name in todo:
        P = corpus[name]
        ref_date = parse_date(P.get('suvestine_from')) or parse_date(P.get('priimtas'))
        arts = {a['key']: a for a in P['articles']}
        title_low = (P.get('title') or '').lower()
        _is_amend = args.category == 'amending'
        _trow = None; _thow = None
        if _is_amend:
            _trow, _thow = amending_target_row(idx, P.get('title') or '', P['articles'], ref_date)
        cctx = {'self_is_code': ('kodeks' in title_low) or P.get('rusis') == 'Kodeksas',
                'amending_target': ((_trow.get('atv_dok_nr') if _trow else 'UNRESOLVED') if _is_amend else None)}
        flags = 0
        for a in P['articles']:
            s = a['norm_text']
            for st, en, kind, keys in occurrences(s):
                target = classify_at(s, st, name, cctx)
                pm = PART_RE.match(s, en); part = f"{pm.group(1)}-{pm.group(2)}" if pm and pm.group(2) else (pm.group(1) if pm else None)
                pts = []
                ptm = POINT_RE.match(s, en + (pm.end() - en if pm else 0)) if pm else POINT_RE.match(s, en)
                if ptm: pts = [ptm.group(1)]
                seg = s[ns['sentence_start'](s, st):st]
                ctx = re.sub(r'\s+', ' ', s[max(0, st-100):en+50])
                rec = {'act': name, 'dok_nr': P.get('dok_nr'), 'source_suvestine': P.get('suvestine_from'),
                       'from_article': a['key'], 'kind': kind, 'keys': keys, 'target': target, 'part': part, 'points': pts, 'ctx': ctx}
                if target == name:
                    bad = None
                    for k in keys:
                        r = check_provision(arts, k, part, pts)
                        if r != 'ok': bad = (k, r); break
                    if bad and _is_amend and _trow and bad[1] in ('missing', 'part_missing'):
                        rec['target'] = 'TARGET'
                        apply_target(rec, keys, part, pts, _trow, _thow, ref_date, name)
                    else:
                        rec['result'] = f'self_{bad[1]}:{bad[0]}' if bad else 'ok_self'
                elif target in sample9:
                    bad = None
                    for k in keys:
                        r = check_provision(sample9[target], k, part, pts)
                        if r != 'ok': bad = (k, r); break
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
                        rec['result'] = 'unresolved_otherlaw'; rec['identifiers'] = {'dok_nr': dok, 'quoted': quoted, 'phrase': phrase}
                    else:
                        rec['target_row'] = {'dok_nr': row.get('atv_dok_nr'), 'pavadinimas': (row.get('pavadinimas') or '')[:90], 'how': how}
                        di = parse_date(row.get('isigalioja')); dn = parse_date(row.get('negalioja'))
                        if ref_date and di and ref_date < di: rec['result'] = 'other_not_yet_in_force'
                        elif ref_date and dn and dn <= ref_date: rec['result'] = 'BROKEN_ACT_repealed'
                        else: rec['result'] = 'resolved_otherlaw_in_force'
                        tdok = (row.get('atv_dok_nr') or '').strip()
                        tarts = None; tkind = None
                        if tdok in sample9_by_dok:
                            tarts = sample9[sample9_by_dok[tdok]]; tkind = 'sample9prov'
                        elif tdok in by_dok and by_dok[tdok] != name:
                            tarts = {x['key']: x for x in corpus[by_dok[tdok]]['articles']}; tkind = 'prov'
                        if tarts is not None:
                            bad = None
                            for k in keys:
                                r = check_provision(tarts, k, part, pts)
                                if r != 'ok': bad = (k, r); break
                            rec['result'] += f'|{tkind}_{bad[1]}:{bad[0]}' if bad else f'|{tkind}_ok'
                elif target == 'TARGET':
                    if _trow is None:
                        rec['result'] = 'amending_target_unresolved'; rec['target_how'] = _thow
                    else:
                        apply_target(rec, keys, part, pts, _trow, _thow, ref_date, name)
                else:
                    rec['result'] = f'classified_{target}'
                results.append(rec)
                if is_flag(rec): flags += 1
        per_act[name] = {'dok_nr': P.get('dok_nr'), 'title': (P.get('title') or '')[:80],
                         'suvestine_from': P.get('suvestine_from'), 'articles': len(P['articles']),
                         'dup_headings': P.get('dup_headings'), 'flags': flags,
                         'is_amending': _is_amend,
                         'amending_target': ({'dok_nr': _trow.get('atv_dok_nr'), 'pavadinimas': (_trow.get('pavadinimas') or '')[:90], 'how': _thow} if _trow else (_thow if _is_amend else None))}
        if len(per_act) % 1000 == 0:
            print(f'  resolved {len(per_act)}/{len(todo)} acts elapsed={time.time()-t0:.0f}s', flush=True)
    counts = Counter(r['result'].split(':')[0] for r in results)
    out = os.path.join(BASE, 'amending_results.json' if args.category == 'amending' else 'corpus_results.json')
    json.dump({'per_act': per_act, 'results': results, 'counts_prefix': dict(counts)},
              open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print(f'\nacts={len(per_act)} articles={sum(v["articles"] for v in per_act.values())} refs={len(results)} elapsed={time.time()-t0:.0f}s')
    for k, c in counts.most_common(): print(f'  {k}: {c}')
    flag_rows = [r for r in results if is_flag(r)]
    print(f'flag rows: {len(flag_rows)}')
    for r in flag_rows[:60]:
        print('FLAG', r['result'], '|', r['act'], r.get('dok_nr'), 'art', r['from_article'], '->', r['target'], r['keys'], 'part', r.get('part'), '|', r['ctx'][:160])
    print('\nwrote', out)

if __name__ == '__main__':
    main()
