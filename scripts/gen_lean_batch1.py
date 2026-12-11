"""Batch 1 promotion: temporal candidates hand-adjudicated from 103 repealed_before_date rows.

Promoted (adoption AFTER repeal; see docs/BATCH1_REPORT.md for demoted groups):
 LT-010     XII-1818 -> BVK 149/150 (new atoIX994, articoloInesistente in current tree)
 LT-011     XIV-635 -> IX-2135 art63 part3 (new atoIX2135, dalisInesistente)
 LT-012     XIV-2406 -> VIII-450 art11 (new atoVIII450, articoloAbrogato)
Plus extra theorem: XV-155 -> PVM 122(3) occurrence of LT-007 (no new error entry).
Demoted after date check: XI-1480->CPK (adopted 2011, repeals 2012/2014: spent instructions),
XIV-785->ANK591 (adopted 2021, repeal 2023: consolidated retention), XIV-1732->VIII-450 art11
(the repealing act itself, transitional).
Generates Gen modules for IX994/IX2135/VIII450, LtLaw/RepertiBatch1.lean, appends errori.json.
"""
import json, os, re

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJ = BASE
CORPUS = os.path.join(BASE, 'extracted_corpus')
DOCX = os.path.join(BASE, 'corpus_docx')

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

def iso_of(n):
    s = str(n)
    return f'{s[:4]}-{s[4:6]}-{s[6:]}' if len(s) == 8 else None

def dtree_literal(vals):
    if not vals: return '.leaf'
    mid = len(vals) // 2
    return f'(.node {dtree_literal(vals[:mid])} {vals[mid]} {dtree_literal(vals[mid+1:])})'

def ptree_literal(parts_sorted):
    if not parts_sorted: return '.leaf'
    mid = len(parts_sorted) // 2
    enc, rdate, pts = parts_sorted[mid]
    return f'(.node {ptree_literal(parts_sorted[:mid])} (Dalis.mk {enc} {rdate} {dtree_literal(pts)}) {ptree_literal(parts_sorted[mid+1:])})'

def stree_literal(arts_sorted):
    if not arts_sorted: return '.leaf'
    mid = len(arts_sorted) // 2
    a = arts_sorted[mid]
    parts_sorted = sorted(((enc_part(k), v.get('repeal_date', 0), v.get('points', [])) for k, v in a.get('parts', {}).items()))
    lit = f"(Straipsnis.mk {enc_art(a['key'])} {'true' if a.get('placeholder') else 'false'} {a.get('repeal_date', 0)} {'true' if a.get('parts') else 'false'} {ptree_literal(parts_sorted)})"
    return f'(.node {stree_literal(arts_sorted[:mid])} {lit} {stree_literal(arts_sorted[mid+1:])})'

def dedup_arts(arts):
    best = {}
    for a in arts:
        sc = (bool((a.get('norm_text') or '').strip()), len(a.get('parts', {})), bool(a.get('placeholder')))
        if a['key'] not in best or sc > best[a['key']][0]:
            best[a['key']] = (sc, a)
    return [v[1] for v in best.values()]

def find_repeal_law(fname, target_key):
    path = os.path.join(DOCX, fname)
    if not os.path.exists(path): return None
    _ep = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extractor.py')
    src = open(_ep, encoding='utf-8').read().split("if __name__ == '__main__':")[0]
    ns = {'__file__': _ep}; exec(src, ns)
    try:
        import zipfile, xml.etree.ElementTree as ET
        z = zipfile.ZipFile(path)
        root = ET.fromstring(z.read('word/document.xml'))
        texts = []
        for p in root.iter(ns['W'] + 'p'):
            t = ''.join((n.text or '') for n in p.iter(ns['W'] + 't'))
            if t.strip(): texts.append(t.strip())
        base = target_key.split('-')[0]
        for i, t in enumerate(texts):
            if re.match(rf'^{re.escape(base)}(?:\s*\(\d+\)|\s+\d+)?\s+straipsnis\b', t):
                seg = ' '.join(texts[i:i+40])
                m = re.search(r'Neteko galios nuo \d{4}-\d{2}-\d{2}.{0,400}?Nr\.\s*([A-ZIVX]+-\d+),\s*(\d{4}-\d{2}-\d{2})', seg, re.S)
                if m: return [m.group(1), m.group(2)]
                break
    except Exception as e:
        print('repeal_law search fail', e)
    return None

def quote_for(act, from_art, to_key):
    A = json.load(open(os.path.join(CORPUS, act + '.json'), encoding='utf-8'))
    by = {a['key']: a for a in A['articles']}
    a = by.get(from_art)
    if not a: return ''
    s = a['norm_text']
    for m in re.finditer(r'straipsni', s):
        window = s[max(0, m.start()-45):m.start()]
        if re.search(r'(?<![\d.])' + re.escape(to_key) + r'(?![\d])', window):
            st = s.rfind('. ', 0, m.start()) + 2
            if st < 2: st = max(0, m.start() - 200)
            en = s.find('. ', m.end())
            return s[st: en + 1 if en > 0 else len(s)].strip()[:700]
    return s[:300]

def gen_module(code, stem):
    A = json.load(open(os.path.join(CORPUS, stem + '.json'), encoding='utf-8'))
    arts = dedup_arts(A['articles'])
    arts_sorted = sorted(arts, key=lambda x: enc_art(x['key']))
    encs = [enc_art(a['key']) for a in arts]
    verif = 'true' if arts and len(encs) == len(set(encs)) else 'false'
    lines = ['import LtLaw.Model', 'set_option maxRecDepth 200000', 'namespace LtLaw.Gen', 'open LtLaw', '',
             f"/-- {A.get('title','')} ({A.get('dok_nr','')}, {A.get('dokumento_id','')}) suvestine nuo {A.get('suvestine_from')} -/",
             f'def ato{code} : Aktas :=',
             f"  Aktas.mk false 0 {stree_literal(arts_sorted)} {verif}", '', 'end LtLaw.Gen']
    open(os.path.join(PROJ, 'LtLaw', 'Gen', code + '.lean'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(f'wrote Gen/{code}.lean articles={len(arts)} verificabile={verif}')
    return A

def main():
    for code, stem in [('IX994', 'IX-994'), ('IX2135', 'IX-2135'), ('VIII450', 'VIII-450')]:
        gen_module(code, stem)
    rep = ['import LtLaw.Model', 'import LtLaw.Gen.CPK', 'import LtLaw.Gen.ANK', 'import LtLaw.Gen.IX751',
           'import LtLaw.Gen.IX994', 'import LtLaw.Gen.IX2135', 'import LtLaw.Gen.VIII450', '',
           'namespace LtLaw.RepertiBatch1', 'open LtLaw LtLaw.Gen', '']
    # (theorem_name, target_module, enc_art, enc_part, data, esito, comment)
    thms = [
        ('xii1818_i_bvk149_inesistente', 'atoIX994', 14900, 0, 20150623, 'articoloInesistente', 'XII-1818 -> BVK 149 (2015 edition: placeholder repealed 2010-03-01)'),
        ('xii1818_i_bvk150_inesistente', 'atoIX994', 15000, 0, 20150623, 'articoloInesistente', 'XII-1818 -> BVK 150'),
        ('xiv635_60_i_63p3_inesistente', 'atoIX2135', 6300, 300, 20211111, 'dalisInesistente', 'XIV-635 art.60 -> IX-2135 63(3)'),
        ('xiv2406_i_viii450_11_abrogato', 'atoVIII450', 1100, 0, 20231219, 'articoloAbrogato', 'XIV-2406 -> VIII-450 11'),
        ('xv155_25_i_pvm122_abrogato', 'atoIX751', 12200, 300, 20250410, 'articoloAbrogato', 'XV-155 art.25 -> PVM 122(3) (LT-007 occurrence)'),
    ]
    for nm, mod, ea, ep, data, es, comment in thms:
        rep.append(f'/-- {comment} -/')
        rep.append(f'theorem {nm} : esito {mod} ⟨1, {ea}, {ep}, 0, {data}⟩ = .{es} := by decide +kernel +revert')
        rep.append('')
    rep.append('end LtLaw.RepertiBatch1')
    open(os.path.join(PROJ, 'LtLaw', 'RepertiBatch1.lean'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
    print('wrote RepertiBatch1.lean')
    # root imports (append new modules if missing)
    root = open(os.path.join(PROJ, 'LtLaw.lean'), encoding='utf-8').read().splitlines()
    for extra in ['import LtLaw.Gen.IX994', 'import LtLaw.Gen.IX2135', 'import LtLaw.Gen.VIII450', 'import LtLaw.RepertiBatch1']:
        if extra not in root: root.append(extra)
    open(os.path.join(PROJ, 'LtLaw.lean'), 'w', encoding='utf-8').write('\n'.join(root) + '\n')
    # errori.json append LT-010..
    epath = os.path.join(PROJ, 'rezultatai', 'errori.json')
    errs = [e for e in json.load(open(epath, encoding='utf-8')) if e['id'] <= 'LT-009']
    def entry(citing, from_art, target, tkey, part, data_iso, repeal_iso, repeal_law, quote, thm, note=None):
        e = {'id': '', 'kategorija': 'articoloAbrogato', 'laipsnis': 'tikras',
             'cituojantis_aktas': citing, 'cituojantis_straipsnis': from_art,
             'cituojamas_aktas': target, 'cituojamas_straipsnis': tkey,
             'cituojama_dalis': part, 'cituojami_punktai': [],
             'citatos_data': data_iso, 'citata': quote,
             'tikslas_panaikintas': repeal_iso, 'panaikinantis_istatymas': repeal_law,
             'lean_teoremas': thm, 'resolver_rezultatas': 'temporal_repealed_before_date_docx_verified'}
        if note: e['pastaba'] = note
        return e
    viii450_11_law = find_repeal_law('VIII-450.docx', '11')
    new = [
        entry('XII-1818', '87', 'BVK (IX-994)', '149 ir 150', None, '2015-06-23', '2010-03-01', None, quote_for('XII-1818', '87', '149'), 'xii1818_i_bvk149_inesistente',
              note='Inserted BVK text (2015) references arts. 149-150 already repealed 2010-03-01 (2015 edition placeholders; absent in current BVK). Theorems for both keys.'),
        entry('XIV-635', '60', 'IX-2135 (Elektroninių ryšių)', '63', '3', '2021-11-11', None, None, quote_for('XIV-635', '60', '63'), 'xiv635_60_i_63p3_inesistente',
              note='Art. 63 has parts 1-2 only in 2021 edition and current corpus; part 3 never existed in checked editions.'),
        entry('XIV-2406', '2', 'VIII-450 (Profesinio mokymo)', '11', None, '2023-12-19', '2023-09-01', viii450_11_law, quote_for('XIV-2406', '2', '11'), 'xiv2406_i_viii450_11_abrogato'),
    ]
    for i, e in enumerate(new, start=10):
        e['id'] = f'LT-{i:03d}'
    errs = errs + new
    json.dump(errs, open(epath, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'errori.json now {len(errs)} errors')
    for e in new: print(e['id'], e['cituojantis_aktas'], e['cituojantis_straipsnis'], '->', e['cituojamas_aktas'], e['cituojamas_straipsnis'], e['tikslas_panaikintas'], e['panaikinantis_istatymas'])

if __name__ == '__main__':
    main()
