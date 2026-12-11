"""Extend Lean project with LT-006..009 acts (I-446, IX-751, IX-2206, I-1143).

Generates LtLaw/Gen/<code>.lean provision trees from extracted_corpus JSON,
LtLaw/RepertiNew.lean with per-error + aggregate theorems (decide +kernel +revert),
appends LT-006..009 to rezultatai/errori.json. Idempotent for LT-006..009 entries.
"""
import json, os, re

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJ = BASE
CORPUS = os.path.join(BASE, 'extracted_corpus')
DOCX = os.path.join(BASE, 'corpus_docx')

TARGETS = [  # (code, dok_nr, fname_stem, errors[(from_art, to_key, part)], controls[(from_art, to_key, part)])
    ('I446', 'I-446', 'I-446', [('64', '55', None)], [('64', '59', None)]),
    ('IX751', 'IX-751', 'IX-751', [('88-1', '122', '3')], [('88-1', '49', '1')]),
    ('IX2206', 'IX-2206', 'IX-2206', [('140-8', '140-16', None), ('140-8', '140-16', None)], [('140-8', '79', None)]),
    ('I1143', 'I-1143', 'I-1143', [('26', '16-2', None)], [('26', '17', '1')]),
]

def enc_art(key):
    if '-' in key:
        base, sub = key.rsplit('-', 1); sub_i = int(sub)
    else:
        base, sub_i = key, 0
    if '.' in base:
        major, minor = base.split('.', 1)
        return int(major) * 10_000_000 + int(minor) * 100 + sub_i
    return int(base) * 100 + sub_i

def enc_part(key):
    if '-' in key:
        b, s = key.rsplit('-', 1); return int(b) * 100 + int(s)
    return int(key) * 100

def yyyymmdd(iso):
    if not iso: return 0
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', str(iso))
    return int(m.group(1)) * 10000 + int(m.group(2)) * 100 + int(m.group(3)) if m else 0

def iso_of(n):
    s = str(n)
    return f'{s[:4]}-{s[4:6]}-{s[6:]}' if len(s) == 8 else None

def dtree_literal(sorted_vals):
    if not sorted_vals: return '.leaf'
    mid = len(sorted_vals) // 2
    l = dtree_literal(sorted_vals[:mid]); r = dtree_literal(sorted_vals[mid+1:])
    return f'(.node {l} {sorted_vals[mid]} {r})'

def ptree_literal(parts_sorted):
    if not parts_sorted: return '.leaf'
    mid = len(parts_sorted) // 2
    enc, rdate, pts = parts_sorted[mid]
    l = ptree_literal(parts_sorted[:mid]); r = ptree_literal(parts_sorted[mid+1:])
    return f'(.node {l} (Dalis.mk {enc} {rdate} {dtree_literal(pts)}) {r})'

def stree_literal(arts_sorted):
    if not arts_sorted: return '.leaf'
    mid = len(arts_sorted) // 2
    a = arts_sorted[mid]
    parts_sorted = sorted(((enc_part(k), v.get('repeal_date', 0), v.get('points', [])) for k, v in a.get('parts', {}).items()))
    lit = f"(Straipsnis.mk {enc_art(a['key'])} {'true' if a.get('placeholder') else 'false'} {a.get('repeal_date', 0)} {'true' if a.get('parts') else 'false'} {ptree_literal(parts_sorted)})"
    l = stree_literal(arts_sorted[:mid]); r = stree_literal(arts_sorted[mid+1:])
    return f'(.node {l} {lit} {r})'

def sim(arts_by_key, key, part, data):
    a = arts_by_key.get(key)
    if a is None: return 'articoloInesistente'
    if a.get('placeholder') and (a.get('repeal_date', 0) == 0 or a.get('repeal_date', 0) <= data): return 'articoloAbrogato'
    if not part or not a.get('parts'): return 'ok'
    pent = a['parts'].get(part)
    if pent is None:
        return 'dalisInesistente' if part.split('-')[0] not in a['parts'] else 'ok'
    if pent.get('repeal_date') and pent['repeal_date'] <= data: return 'dalisAbrogato'
    return 'ok'

def find_repeal_law(fname, target_key):
    """Best-effort: search DOCX segment after target heading for repeal act Nr./date."""
    path = os.path.join(DOCX, fname)
    if not os.path.exists(path): return None
    _ep = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extractor.py')
    src = open(_ep, encoding='utf-8').read().split("if __name__ == '__main__':")[0]
    ns = {'__file__': _ep}; exec(src, ns)
    try:
        import zipfile, xml.etree.ElementTree as ET
        z = zipfile.ZipFile(path)
        root = ET.fromstring(z.read('word/document.xml'))
        W = ns['W']
        texts = []
        for p in root.iter(W + 'p'):
            t = ''.join((n.text or '') for n in p.iter(W + 't'))
            if t.strip(): texts.append(t.strip())
        for i, t in enumerate(texts):
            if re.match(rf'^{re.escape(target_key.split("-")[0])}(?:\s*\(\d+\)|\s+\d+)?\s+straipsnis\b', t) and \
               (target_key.split('-')[0] in t[:12]):
                seg = ' '.join(texts[i:i+40])
                m = re.search(r'Neteko galios nuo \d{4}-\d{2}-\d{2}.{0,400}?Nr\.\s*([A-ZIVX]+-\d+),\s*(\d{4}-\d{2}-\d{2})', seg, re.S)
                if m: return (m.group(1), m.group(2))
                break
    except Exception as e:
        print('repeal_law search fail', e)
    return None

def quote_for(norm_text_by_key, from_art, to_key):
    a = norm_text_by_key.get(from_art)
    if not a: return ''
    s = a['norm_text']
    for m in re.finditer(r'straipsni', s):
        window = s[max(0, m.start()-40):m.start()]
        if re.search(r'(?<![\d.])' + re.escape(to_key) + r'(?![\d])', window):
            st = s.rfind('. ', 0, m.start()) + 2
            if st < 2: st = max(0, m.start() - 200)
            en = s.find('. ', m.end())
            return s[st: en + 1 if en > 0 else len(s)].strip()[:600]
    return s[:300]

def main():
    rep_lines = ['import LtLaw.Model']
    for code, dok, stem, errs, ctrls in TARGETS:
        rep_lines.append(f'import LtLaw.Gen.{code}')
    rep_lines += ['', 'namespace LtLaw.RepertiNew', 'open LtLaw LtLaw.Gen', '']
    new_errors = []
    for code, dok, stem, errs, ctrls in TARGETS:
        A = json.load(open(os.path.join(CORPUS, stem + '.json'), encoding='utf-8'))
        # dedupe spurious duplicate headings (e.g. empty repeated heading): keep substantive entry
        _best = {}
        for a in A['articles']:
            sc = (bool((a.get('norm_text') or '').strip()), len(a.get('parts', {})), bool(a.get('placeholder')))
            if a['key'] not in _best or sc > _best[a['key']][0]:
                _best[a['key']] = (sc, a)
        arts = [v[1] for v in _best.values()]
        by_key = {a['key']: a for a in arts}
        data = yyyymmdd(A.get('suvestine_from'))
        arts_sorted = sorted(arts, key=lambda x: enc_art(x['key']))
        _encs = [enc_art(a['key']) for a in arts]
        _verif = 'true' if arts and len(_encs) == len(set(_encs)) else 'false'
        lines = ['import LtLaw.Model', 'set_option maxRecDepth 200000', 'namespace LtLaw.Gen', 'open LtLaw', '',
                 f"/-- {A.get('title','')} ({dok}, {A.get('dokumento_id','')}) suvestine nuo {A.get('suvestine_from')} -/",
                 f'def ato{code} : Aktas :=',
                 f"  Aktas.mk false 0 {stree_literal(arts_sorted)} {_verif}",
                 '', 'end LtLaw.Gen']
        open(os.path.join(PROJ, 'LtLaw', 'Gen', code + '.lean'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
        print(f'wrote Gen/{code}.lean articles={len(arts)}')
        # refs list: errors + controls
        refs = []
        rid = 0
        for fa, tk, part in errs + ctrls:
            rid += 1
            refs.append({'id': rid, 'from_art': fa, 'key': tk, 'part': part,
                         'sim': sim(by_key, tk, part, data)})
        exp = [(r['id'], r['sim']) for r in refs if r['sim'] != 'ok']
        exp_lit = '[' + ', '.join(f'({i}, .{o})' for i, o in exp) + ']' if exp else '[]'
        refs_lit = '[' + ', '.join(f"⟨{r['id']}, {enc_art(r['key'])}, {enc_part(r['part']) if r['part'] else 0}, 0, {data}⟩" for r in refs) + ']'
        rep_lines.append(f'theorem guasti_{code.lower()} : guasti ato{code} {refs_lit} = {exp_lit} := by decide +kernel +revert')
        rep_lines.append('')
        _seen_thm = set()
        for r in refs:
            if r['sim'] == 'ok': continue
            nm = f"{code.lower()}_{r['from_art'].replace('-', '_').replace('.', '_')}_i_{r['key'].replace('-', '_').replace('.', '_')}_abrogato"
            if nm in _seen_thm: continue
            _seen_thm.add(nm)
            rep_lines.append(f"/-- {dok} art. {r['from_art']} -> {dok} art. {r['key']}{' dal. ' + r['part'] if r['part'] else ''}: tikslas panaikintas. -/")
            rep_lines.append(f"theorem {nm} : esito ato{code} ⟨{r['id']}, {enc_art(r['key'])}, {enc_part(r['part']) if r['part'] else 0}, 0, {data}⟩ = .{r['sim']} := by decide +kernel +revert")
            rep_lines.append('')
            tp = by_key.get(r['key'], {})
            rdate = tp.get('repeal_date') or None
            if r['part'] and tp.get('parts', {}).get(r['part'], {}).get('repeal_date'):
                rdate = tp['parts'][r['part']]['repeal_date']
            new_errors.append({
                'id': f'LT-{len(new_errors):03d}',  # renumbered below
                'kategorija': r['sim'], 'laipsnis': 'tikras',
                'cituojantis_aktas': dok, 'cituojantis_straipsnis': r['from_art'],
                'cituojamas_aktas': dok, 'cituojamas_straipsnis': r['key'],
                'cituojama_dalis': r['part'], 'cituojami_punktai': [],
                'citatos_data': str(data),
                'citata': quote_for(by_key, r['from_art'], r['key']),
                'tikslas_panaikintas': iso_of(rdate) if rdate else None,
                'panaikinantis_istatymas': find_repeal_law(A.get('fname', stem + '.docx'), r['key']),
                'cituojantis_url': f"https://e-tar.lt/portal/lt/legalAct/{A.get('dokumento_id','')}",
                'tikslas_url': f"https://e-tar.lt/portal/lt/legalAct/{A.get('dokumento_id','')}",
                'lean_teoremas': nm,
                'resolver_rezultatas': 'self_repealed_placeholder' if r['sim'] == 'articoloAbrogato' else r['sim'],
            })
        for r in refs:
            if r['sim'] != 'ok': continue
            nm = f"{code.lower()}_{r['from_art'].replace('-', '_').replace('.', '_')}_i_{r['key'].replace('-', '_').replace('.', '_')}_ok"
            rep_lines.append(f"theorem {nm} : esito ato{code} ⟨{r['id']}, {enc_art(r['key'])}, {enc_part(r['part']) if r['part'] else 0}, 0, {data}⟩ = .ok := by decide +kernel +revert")
            rep_lines.append('')
    rep_lines.append('end LtLaw.RepertiNew')
    open(os.path.join(PROJ, 'LtLaw', 'RepertiNew.lean'), 'w', encoding='utf-8').write('\n'.join(rep_lines) + '\n')
    print('wrote RepertiNew.lean')
    # root imports
    root_lines = ['import LtLaw.Model', 'import LtLaw.Testo']
    for a in ['CK', 'BK', 'BPK', 'CPK', 'DK', 'ANK', 'ABTI', 'KEL', 'VVT']:
        root_lines.append(f'import LtLaw.Gen.{a}')
    for code, dok, stem, errs, ctrls in TARGETS:
        root_lines.append(f'import LtLaw.Gen.{code}')
    root_lines += ['import LtLaw.Reperti', 'import LtLaw.RepertiNew']
    open(os.path.join(PROJ, 'LtLaw.lean'), 'w', encoding='utf-8').write('\n'.join(root_lines) + '\n')
    # errori.json: keep LT-001..005, replace 006+ with new
    epath = os.path.join(PROJ, 'rezultatai', 'errori.json')
    errs_old = json.load(open(epath, encoding='utf-8'))
    keep = [e for e in errs_old if e['id'] in ('LT-001', 'LT-002', 'LT-003', 'LT-004', 'LT-005')]
    for i, e in enumerate(new_errors, start=6):
        e['id'] = f'LT-{i:03d}'
    all_errs = keep + new_errors
    json.dump(all_errs, open(epath, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'errori.json now {len(all_errs)} errors')
    for e in all_errs: print(e['id'], e['cituojantis_aktas'], e['cituojantis_straipsnis'], '->', e['cituojamas_straipsnis'], e['tikslas_panaikintas'], e['panaikinantis_istatymas'])

if __name__ == '__main__':
    main()
