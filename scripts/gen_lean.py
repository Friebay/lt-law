"""Step 3 generator: extracted_v1 + resolver_v1_results + tar_index + DOCX
-> lt-law/ Lean project (LtLaw/Gen/<ACT>.lean, LtLaw/Reperti.lean) + rezultatai/errori.json
Mirrors DVNS-Law pattern (per-act `Atto` values, `guasti` aggregate theorems).
"""
import json, re, os, sys
from collections import defaultdict

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJ = BASE
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extractor.py'), encoding='utf-8').read().split("if __name__ == '__main__':")[0]
ns = {}; exec(src, ns)
ACTS = ns['ACTS']

def enc_art(key):
    if '-' in key:
        base, sub = key.rsplit('-', 1)
        sub_i = int(sub)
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

# ---- TAR index rows for sample9 (act-level repeal) ----
TAR_ID = ns['TAR_ID']
tar_rows = {}
want = set(TAR_ID.values())
for line in open(os.path.join(BASE, 'tar_index.jsonl'), encoding='utf-8'):
    r = json.loads(line)
    if r.get('dokumento_id') in want:
        tar_rows[r['dokumento_id']] = r
        if len(tar_rows) == len(want): break
print('tar rows found:', len(tar_rows))

# ---- per-act provision data from DOCX segments ----
def act_provisions(act):
    parsed = ns['parse_act'](act)
    paras = ns['read_paras'](act)
    texts = [ns['plain'](p) for p in paras]
    annex_at = parsed['guards'].get('annex_para') or len(paras)
    arts = parsed['articles']
    out = []
    for j, a in enumerate(arts):
        hi = a['para']
        nxt = arts[j+1]['para'] if j + 1 < len(arts) else annex_at
        repeal_date = 0; repeal_law = None
        parts = {}  # partkey -> set(points)
        cur_part = None
        # Article-level repeal ONLY from the heading para (or a numberless placeholder
        # para right after it) — segment-wide mentions are footnote history of other
        # provisions; a following "1. Neteko galios…" para is a PART repeal (handled below).
        head_join = ns['display'](paras[hi])
        m = re.search(r'Neteko galios nuo (\d{4}-\d{2}-\d{2})', head_join)
        if m: repeal_date = yyyymmdd(m.group(1))
        elif a.get('repealed_placeholder'):
            if hi + 1 < nxt:
                m1 = re.search(r'^Neteko galios nuo (\d{4}-\d{2}-\d{2})', ns['display'](paras[hi + 1]))
                if m1: repeal_date = yyyymmdd(m1.group(1))
            if repeal_date == 0:
                seg_all = ' '.join(ns['display'](paras[pi]) for pi in range(hi, min(nxt, hi + 40)))
                m = re.search(r'Neteko galios nuo (\d{4}-\d{2}-\d{2})', seg_all)
                if m: repeal_date = yyyymmdd(m.group(1))
        if repeal_date:
            seg40 = ' '.join(ns['display'](paras[pi]) for pi in range(hi, min(nxt, hi + 40)))
            m2 = re.search(r'Neteko galios nuo \d{4}-\d{2}-\d{2}.{0,400}?Nr\.\s*([A-ZIVX]+-\d+),\s*(\d{4}-\d{2}-\d{2})', seg40, re.S)
            if m2: repeal_law = (m2.group(1), m2.group(2))
        if repeal_date == 0 and a.get('repealed_placeholder'):
            print(f'  WARN {act} {a["key"]} placeholder without parsed repeal date')
        for pi in range(hi + 1, nxt):
            t = texts[pi]
            if re.match(r'^\d+(?:\.\d+)?(?:\s*\(\d+\)|\s+\d+)?\s*straipsnio redakcija nuo', t):
                break
            d = ns['display'](paras[pi])
            pm = re.match(r'^(\d+(?:-\d+)?)\s*\.\s', d)
            if pm:
                cur_part = pm.group(1)
                ent = parts.setdefault(cur_part, {'points': set(), 'repeal_date': 0, 'repeal_law': None})
                rm = re.search(r'Neteko galios nuo (\d{4}-\d{2}-\d{2})', d[:60])
                if rm:
                    ent['repeal_date'] = yyyymmdd(rm.group(1))
                    ahead = ' '.join(ns['display'](paras[q]) for q in range(pi + 1, min(nxt, pi + 7)))
                    lm = re.search(r'Nr\.\s*([A-ZIVX]+-\d+),\s*(\d{4}-\d{2}-\d{2})', ahead)
                    if lm: ent['repeal_law'] = (lm.group(1), lm.group(2))
                continue
            qm = re.match(r'^(\d+)\)\s', d)
            if qm and cur_part is not None:
                parts[cur_part]['points'].add(int(qm.group(1)))
        out.append({'key': a['key'], 'enc': enc_art(a['key']), 'repeal_date': repeal_date,
                    'abrogato': bool(a.get('repealed_placeholder')) or repeal_date != 0,
                    'repeal_law': repeal_law, 'placeholder': bool(a.get('repealed_placeholder')),
                    'parts': {k: {'points': sorted(v['points']), 'repeal_date': v['repeal_date'], 'repeal_law': v.get('repeal_law')} for k, v in parts.items()},
                    'parts_numerated': len(parts) > 0, 'norm_text': a['norm_text']})
    return parsed, out

def dtree_literal(sorted_vals):
    if not sorted_vals: return '.leaf'
    mid = len(sorted_vals) // 2
    l = dtree_literal(sorted_vals[:mid]); r = dtree_literal(sorted_vals[mid+1:])
    return f'(.node {l} {sorted_vals[mid]} {r})'

def ptree_literal(parts_sorted):
    # parts_sorted: list of (enc, repeal_date, points list)
    if not parts_sorted: return '.leaf'
    mid = len(parts_sorted) // 2
    enc, rdate, pts = parts_sorted[mid]
    l = ptree_literal(parts_sorted[:mid]); r = ptree_literal(parts_sorted[mid+1:])
    return f'(.node {l} (Dalis.mk {enc} {rdate} {dtree_literal(pts)}) {r})'

def stree_literal(arts_sorted):
    if not arts_sorted: return '.leaf'
    mid = len(arts_sorted) // 2
    a = arts_sorted[mid]
    parts_sorted = sorted(((enc_part(k), v['repeal_date'], v['points']) for k, v in a['parts'].items()))
    lit = f"(Straipsnis.mk {a['enc']} {'true' if a['abrogato'] else 'false'} {a['repeal_date']} {'true' if a['parts_numerated'] else 'false'} {ptree_literal(parts_sorted)})"
    l = stree_literal(arts_sorted[:mid]); r = stree_literal(arts_sorted[mid+1:])
    return f'(.node {l} {lit} {r})'

# ---- references (expanded, grouped by target act) ----
sample = {a: json.load(open(os.path.join(BASE, 'extracted_v1', a + '.json'), encoding='utf-8')) for a in ACTS}
def ed_start_int(a):
    m = re.search(r'nuo\s+(\d{4}-\d{2}-\d{2})', sample[a]['guards'].get('suvestine') or '')
    return yyyymmdd(m.group(1)) if m else 0

provisions = {}
for a in ACTS:
    parsed, provs = act_provisions(a)
    provisions[a] = provs
    print(a, 'provisions:', len(provs), 'placeholders:', sum(1 for p in provs if p['placeholder']),
          'with repeal date:', sum(1 for p in provs if p['repeal_date']))

res = json.load(open(os.path.join(BASE, 'resolver_v1_results.json'), encoding='utf-8'))
refs_by_target = defaultdict(list)
expanded_meta = []  # parallel info for theorems/errors
for rec in res:
    tgt = rec['target_class']
    if tgt not in ACTS: continue
    if rec['kind'] == 'range':
        g1, g2, g3, g4 = rec['ref']
        keys = [f'{g1}-{g2}' if g2 else g1, f'{g3}-{g4}' if g4 else g3]
    else:
        keys = list(rec['ref'])
    for k in keys:
        refs_by_target[tgt].append({'from_act': rec['from_act'], 'from_article': rec['from_article'],
                                     'key': k, 'part': rec.get('part'), 'points': rec.get('points') or [],
                                     'data': ed_start_int(rec['from_act']), 'rec': rec})
for tgt in ACTS:
    for i, r in enumerate(refs_by_target[tgt], start=1):
        r['id'] = i

def sim_esito(tgt, r):
    amap = {p['key']: p for p in provisions[tgt]}
    a = amap.get(r['key'])
    if a is None: return 'articoloInesistente'
    if a['abrogato'] and (a['repeal_date'] == 0 or a['repeal_date'] <= r['data']): return 'articoloAbrogato'
    if not r['part'] or not a['parts_numerated']: return 'ok'
    pk = r['part']
    pent = a['parts'].get(pk)
    if pent is None:
        # tolerate sub-part forms via base part presence (resolver fallback)
        if pk.split('-')[0] not in a['parts']: return 'dalisInesistente'
        return 'ok'
    if pent['repeal_date'] and pent['repeal_date'] <= r['data']: return 'dalisAbrogato'
    if r['points']:
        have = set(pent['points'])
        if have and int(r['points'][0]) not in have: return 'punktasInesistente'
    return 'ok'

expected_guasti = {}
for tgt in ACTS:
    exp = []
    for r in refs_by_target[tgt]:
        o = sim_esito(tgt, r)
        r['sim'] = o
        if o != 'ok': exp.append((r['id'], o))
    expected_guasti[tgt] = exp
    print(tgt, 'refs:', len(refs_by_target[tgt]), 'expected guasti:', exp)

# ---- emit Lean files ----
os.makedirs(os.path.join(PROJ, 'LtLaw', 'Gen'), exist_ok=True)
os.makedirs(os.path.join(PROJ, 'rezultatai'), exist_ok=True)
for a in ACTS:
    row = tar_rows.get(TAR_ID[a], {})
    abrogato = 'true' if (row.get('galioj_busena') or '') == 'negalioja' else 'false'
    repeal_nat = yyyymmdd(row.get('negalioja'))
    arts_sorted = sorted(provisions[a], key=lambda x: x['enc'])
    lines = []
    lines.append('import LtLaw.Model')
    lines.append('set_option maxRecDepth 200000')
    lines.append('namespace LtLaw.Gen')
    lines.append('open LtLaw')
    lines.append('')
    lines.append(f"/-- {row.get('pavadinimas','')} ({row.get('atv_dok_nr','')}, {row.get('dokumento_id','')}) -/")
    lines.append(f"def ato{a} : Aktas :=")
    lines.append(f"  Aktas.mk {abrogato} {repeal_nat} {stree_literal(arts_sorted)} true")
    lines.append('')
    lines.append(f'def rinviai{a} : List Rinvio :=')
    if refs_by_target[a]:
        lines.append('  [' + ', '.join(
            f"⟨{r['id']}, {enc_art(r['key'])}, {enc_part(r['part']) if r['part'] else 0}, {int(r['points'][0]) if r['points'] else 0}, {r['data']}⟩"
            for r in refs_by_target[a]) + ']')
    else:
        lines.append('  []')
    lines.append('')
    lines.append('end LtLaw.Gen')
    open(os.path.join(PROJ, 'LtLaw', 'Gen', a + '.lean'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('wrote Gen/' + a + '.lean')

def thm_name(*parts):
    return re.sub(r'[^A-Za-z0-9_]', '_', '_'.join(str(p) for p in parts))

rep = []
rep.append('import LtLaw.Model')
rep.append('import LtLaw.Testo')
for a in ACTS: rep.append(f'import LtLaw.Gen.{a}')
rep.append('')
rep.append('namespace LtLaw.Reperti')
rep.append('open LtLaw LtLaw.Gen')
rep.append('')
for a in ACTS:
    exp = expected_guasti[a]
    exp_lit = '[' + ', '.join(f'({i}, .{o})' for i, o in exp) + ']' if exp else '[]'
    rep.append(f'theorem guasti_{a.lower()} : guasti ato{a} rinviai{a} = {exp_lit} := by decide +kernel +revert')
rep.append('')
# per-error theorems
err_n = 0
for tgt in ACTS:
    for r in refs_by_target[tgt]:
        if r['sim'] != 'ok':
            err_n += 1
            nm = thm_name(r['from_act'].lower(), 'art', r['from_article'], 'i', tgt.lower(), r['key'], 'abrogato')
            rep.append(f"/-- {r['from_act']} art. {r['from_article']} -> {tgt} art. {r['key']}"
                       f"{' dal. ' + r['part'] if r['part'] else ''}: tikslas panaikintas {r['data']}. -/")
            rep.append(f"theorem {nm} : esito ato{tgt} ⟨{r['id']}, {enc_art(r['key'])}, {enc_part(r['part']) if r['part'] else 0}, {int(r['points'][0]) if r['points'] else 0}, {r['data']}⟩ = .{r['sim']} := by decide +kernel +revert")
            rep.append('')
# positive controls
controls = [('DK', '137', 'dk_137_egzistuoja'), ('CK', '6.228-7', 'ck_6228_7_ok'), ('BK', '147-2', 'bk_147_2_ok')]
for tgt, key, nm in controls:
    cand = [r for r in refs_by_target[tgt] if r['key'] == key and r['sim'] == 'ok']
    if cand:
        r = cand[0]
        rep.append(f"theorem {nm} : esito ato{tgt} ⟨{r['id']}, {enc_art(key)}, {enc_part(r['part']) if r['part'] else 0}, {int(r['points'][0]) if r['points'] else 0}, {r['data']}⟩ = .ok := by decide +kernel +revert")
        rep.append('')
# duplicate-number theorems (small acts)
for a in ['KEL', 'VVT', 'ABTI']:
    keys_enc = [p['enc'] for p in provisions[a]]
    rep.append(f"theorem be_dublikatu_{a.lower()} : duplicati [{', '.join(map(str, keys_enc))}] = [] := by decide +kernel +revert")
    rep.append('')
rep.append('end LtLaw.Reperti')
open(os.path.join(PROJ, 'LtLaw', 'Reperti.lean'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
print('wrote Reperti.lean, per-error theorems:', err_n)

root = ['import LtLaw.Model', 'import LtLaw.Testo'] + [f'import LtLaw.Gen.{a}' for a in ACTS] + ['import LtLaw.Reperti']
open(os.path.join(PROJ, 'LtLaw.lean'), 'w', encoding='utf-8').write('\n'.join(root) + '\n')

# ---- errori.json (verified errors) ----
errs = []
prov_by_key = {a: {p['key']: p for p in provisions[a]} for a in ACTS}
for tgt in ACTS:
    for r in refs_by_target[tgt]:
        if r['sim'] == 'ok': continue
        rec = r['rec']
        # exact quote: sentence around key in citing article norm_text
        art = [x for x in sample[r['from_act']]['articles'] if x['key'] == r['from_article']]
        quote = rec['ctx']
        if art:
            s = art[0]['norm_text']
            mm = re.search(re.escape(r['key'].replace('-', '-')) , s)
            if mm:
                st = s.rfind('. ', 0, mm.start()) + 2
                en = s.find('. ', mm.end())
                quote = s[st: en + 1 if en > 0 else len(s)].strip()
        tp = prov_by_key[tgt].get(r['key'], {})
        if r['sim'] == 'dalisAbrogato' and r['part'] and r['part'] in tp.get('parts', {}):
            _pent = tp['parts'][r['part']]
            _rdate, _rlaw = _pent.get('repeal_date') or None, _pent.get('repeal_law')
        else:
            _rdate, _rlaw = (tp.get('repeal_date') or None), tp.get('repeal_law')
        errs.append({
            'id': f'LT-{len(errs)+1:03d}',
            'kategorija': 'articoloAbrogato' if r['sim'] == 'articoloAbrogato' else r['sim'],
            'laipsnis': 'tikras',
            'cituojantis_aktas': r['from_act'], 'cituojantis_straipsnis': r['from_article'],
            'cituojamas_aktas': tgt, 'cituojamas_straipsnis': r['key'],
            'cituojama_dalis': r['part'], 'cituojami_punktai': r['points'],
            'citatos_data': str(r['data']),
            'citata': quote,
            'tikslas_panaikintas': str(_rdate) if _rdate else None,
            'panaikinantis_istatymas': _rlaw,
            'cituojantis_url': f"https://e-tar.lt/portal/lt/legalAct/{TAR_ID[r['from_act']]}",
            'tikslas_url': f"https://e-tar.lt/portal/lt/legalAct/{TAR_ID[tgt]}",
            'lean_teoremas': thm_name(r['from_act'].lower(), 'art', r['from_article'], 'i', tgt.lower(), r['key'], 'abrogato'),
            'resolver_rezultatas': rec.get('result'),
        })
json.dump(errs, open(os.path.join(PROJ, 'rezultatai', 'errori.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('wrote rezultatai/errori.json with', len(errs), 'errors')
for e in errs: print(e['id'], e['cituojantis_aktas'], e['cituojantis_straipsnis'], '->', e['cituojamas_aktas'], e['cituojamas_straipsnis'], e['tikslas_panaikintas'], e['panaikinantis_istatymas'])
