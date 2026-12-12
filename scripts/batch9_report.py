"""Batch 9 verdict assembly over batch8 pending genuine rows (199).
Manual cluster verdicts from batch9 profile reads + spot DOCX checks
(scripts/batch9_profile.py, scripts/batch9_spot.py). Remainder pending.
Writes data/batch9_verdicts.json. Promotions: 0."""
import json, os, re
from collections import Counter

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
man = {}
for l in open(os.path.join(BASE, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m
def title(act):
    return (man.get(act) or {}).get('pavadinimas', '') or ''

bv = json.load(open(os.path.join(BASE, 'data', 'batch8_verdicts.json'), encoding='utf-8'))['rows']
pend = [r for r in bv if r.get('batch8_verdict') == 'pending_manual_read'
        and r.get('doc_verdict', '').startswith('genuine')]
print('pending in:', len(pend))

def is_fusion(r):
    ks = r.get('keys') or []
    return bool(ks) and all(re.match(r'^\d+\.\d+', str(k)) for k in ks)

def verdict(r):
    t, act, ctx = r['target_dok'], r['act'], (r.get('ctx') or '')
    if t == 'I-2237' and 'registro įstatymo' in title(act).lower():
        return 'wrong_target_register_shadowing', 'citing act amends another registro įstatymas; bare refs resolved to Gyventojų registro (I-2237)'
    if t == 'IX-2206' and act == 'XI-2189' and is_fusion(r):
        return 'g11_decimal_fusion', 'point+article fusion keys (1.49-1, 1.140-1)'
    if t == 'IX-2206' and act == 'XIII-3390':
        return 'wrong_target_chained_amending', 'title amends amending act XIII-2338 art.28; instructions inside quoted text'
    if t == 'VIII-729' and act == 'X-1714' and is_fusion(r):
        return 'g11_decimal_fusion', 'point+article fusion keys (1.16-1 …)'
    if t == 'I-796' and act == 'IX-2537':
        return 'wrong_target_multi_act', 'IX-2537 amends 4 laws; bare ref misrouted to I-796'
    if t == 'I-796' and act in ('X-1039', 'XI-1338'):
        return 'wrong_target_centrine_shadowing', 'citing acts amend Centrinės kredito unijos įstatymas (VIII-1682), not I-796'
    if t == 'I-480' and 'įstatymo 4 straipsnio pakeitimo' in title(act).lower():
        return 'wrong_target_chained_amending', 'sequential date-shift acts amending predecessor act art.4, resolved to I-480'
    if t == 'VIII-1509' and act == 'XIII-828':
        return 'wrong_target_chained_amending', 'title amends amending act XII-2472 art.2; nested instructions'
    if t == 'IX-751' and is_fusion(r):
        return 'g11_decimal_fusion', 'point+article fusion keys (1.5-1, 1.12-1, …)'
    if t == 'IX-2135' and act == 'XIII-105':
        return 'sequential_laid_out_text', 'refers to art.39(8)/(9) as laid out in citing act art.5 (transitional redakcija clause)'
    if t == 'IX-785' and act == 'XII-346' and is_fusion(r):
        return 'g11_decimal_fusion', 'point+article fusion keys (1.365-1, 5.365-1)'
    if t == 'I-1489' and act == 'XIV-1729':
        return 'wrong_target_chained_amending', 'title amends amending act XIV-655 art.1; nested quoted instructions'
    if t == 'I-1489' and act == 'XIV-2093':
        return 'nested_instruction_artefact', 'replacement text is itself an amendment instruction'
    if t == 'IX-1007' and act == 'IX-1708':
        return 'wrong_target_multi_act', 'IX-1708 amends multiple laws; bare refs misrouted to IX-1007'
    if t == 'IX-1007' and act == 'X-457':
        return 'wrong_target_pelno_shadowing', 'ctx explicitly Pelno mokesčio įstatymo 41 straipsnio, resolved to IX-1007'
    if t == 'I-533' and is_fusion(r):
        return 'g11_decimal_fusion', 'point+article fusion key (4.20-1)'
    if t == 'I-533' and act == 'XII-1367':
        return 'wrong_target_chained_amending', 'title amends amending act XI-1773; nested instructions'
    if t == 'I-2455':
        return 'parts_representation_artefact', 'adoption DOCX raw: "13 straipsnis" heading + part 1 marker present; parser parts miss'
    if t == 'VIII-1316' and act == 'XI-84':
        return 'parts_representation_artefact', 'adoption DOCX: "24 straipsnis" heading present, part 2 marked "*2." (asterisk) — parser miss'
    if t in ('XII-800', 'IX-1025') and 'Susitarimo' in ctx:
        return 'wrong_target_treaty_articles', 'Susitarimo straipsnio refs (treaty), resolved to LT ratification act'
    if t == 'I-2223' and act == 'XV-258':
        return 'unnumbered_paragraph_convention', 'I-2223 15-1 parts=[] in current text (ordinal paragraphs); parts 3-5 are paragraph ordinals'
    if t == 'I-678':
        return 'nested_instruction_artefact', 'replacement text is itself an amendment instruction ("Pakeisti 11 stra…")'
    if t == 'IX-2152' and 'įsigalioja' in ctx:
        return 'entry_into_force_list', 'final-provision entry enumeration'
    if t == 'VIII-1981' and act == 'IX-957':
        return 'bibliography_title_internal', 'law-title enumeration with Žin. citations in IX-957 art.44 repeal list'
    if act == 'XII-2015' and 'Konvencijos' in ctx:
        return 'wrong_target_treaty_articles', 'Konvencijos 16 straipsnio ref (treaty), resolved to ratification act target row'
    if act == 'XIV-1855':
        return 'wrong_target_chained_amending', 'title amends amending act XIV-1723 art.1; laid-out instructions'
    if act in ('XIV-1038', 'XIV-2339'):
        return 'nested_instruction_artefact', 'replacement text is itself an amendment instruction'
    if act in ('XIII-986', 'XII-2096'):
        return 'sequential_laid_out_text', 'instruction targets text laid out in citing act art.1 ("1 straipsnyje išdėstyto…")'
    return 'pending_manual_read', 'carryover pending (long tail; see BATCH9 report)'

out = []
for r in pend:
    v, reason = verdict(r)
    rec = dict(r)
    rec['batch9_verdict'] = v
    rec['batch9_reason'] = reason
    out.append(rec)

counts = Counter(r['batch9_verdict'] for r in out)
print('verdict counts:')
for k, v in counts.most_common():
    print(f'  {k}: {v}')
pend2 = [r for r in out if r['batch9_verdict'] == 'pending_manual_read']
print('still pending:', len(pend2), 'top:', Counter(r['target_dok'] for r in pend2).most_common(12))
print('still pending operative:', sum(1 for r in pend2 if r.get('operative_instruction')))
json.dump({'rows': out, 'counts': dict(counts)},
          open(os.path.join(BASE, 'data', 'batch9_verdicts.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('wrote data/batch9_verdicts.json; promotions: 0')
