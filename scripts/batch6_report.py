"""Batch 6 verdict assembly over regenerated batch2_verdicts (805 survivors).
Manual cluster verdicts from batch6 manual reads (see docs/BATCH6_REPORT.md);
remaining genuine_docx rows -> pending_manual_read backlog. Writes
data/batch6_verdicts.json. Promotions: 0."""
import json, os, re
from collections import Counter

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m
bv = json.load(open(os.path.join(B, 'data', 'batch2_verdicts.json'), encoding='utf-8'))['rows']

def title(act):
    return (man.get(act) or {}).get('pavadinimas', '') or ''

def verdict(r):
    dv = r.get('doc_verdict', '')
    if dv == 'extraction_artefact_docx':
        return 'extraction_artefact_docx', None
    if dv == 'unnumbered_convention_docx':
        return 'unnumbered_convention_docx', None
    if dv == 'docx_fetch_fail' or dv == 'no_edition':
        return 'pending_manual_read', 'docx fetch failed'
    t, act, ctx = r['target_dok'], r['act'], (r.get('ctx') or '')
    # --- manually adjudicated clusters (docs/BATCH6_REPORT.md) ---
    if t == 'IX-743':
        if all(re.match(r'^\d+\.\d+', str(k)) for k in (r['keys'] or [])):
            return 'g11_decimal_fusion', 'instruction point fused with article no (CPK spurious dot-keys)'
        return 'pending_manual_read', 'IX-743 non-fusion key'
    if t == 'VIII-1756':
        if all(re.match(r'^\d+\.\d+', str(k)) for k in (r['keys'] or [])):
            return 'g11_decimal_fusion', 'point+article fusion (1.26-2 = pt1 + art26-2)'
        return 'pending_manual_read', 'VIII-1756 non-fusion key'
    if t == 'I-678':
        if 'bankų' in title(act).lower() or 'bankų' in ctx.lower():
            return 'wrong_target_banku_shadowing', ('cites/amends Bankų įstatymas (IX-2085); I-678 is '
                                                    'Lietuvos banko įstatymas, max art 58; stem-identical titles')
        return 'pending_manual_read', 'I-678 row without bankų evidence'
    if t == 'XIII-2077':
        if 'teisinės padėties' in ctx:
            return 'wrong_target_ix2206_shadowing', 'quoted „Dėl užsieniečių teisinės padėties“ (IX-2206), resolved to XIII-2077'
        return 'pending_manual_read', 'XIII-2077 row without quoted-title evidence'
    if t == 'IX-1225':
        if 'civilinės saugos' in title(act).lower():
            return 'wrong_target_civiline_neighbour', 'citing act amends Civilinės saugos įstatymas; resolved to Priešgaisrinės saugos (IX-1225)'
        return 'pending_manual_read', 'IX-1225 non-civiline citing act'
    if t == 'XIII-1127':
        return 'wrong_target_amending_shadowing_ck', 'target is a CK-amending act (XIII-1127); refs are to CK 6.228-x'
    if t == 'XIV-164':
        return 'wrong_target_treaty_articles', '„Susitarimo 598/599... straipsnio“ = EU–UK agreement articles, not XIV-164'
    if t == 'IX-118':
        return 'wrong_target_amending_shadowing', 'X-662 amends KASOKT; IX-118 is a Patentų-law supplement act'
    if t == 'I-1001':
        return 'point_structured_parts', 'articles structured by points/unnumbered paragraphs; parser parts != referenced dalys (batch-2 pattern)'
    if t == 'I-1143':
        return 'occurrence_of_LT009', 'inserted I-1143 art26(13) enumeration incl. 16-2 = the LT-009 locus; no new entry'
    if t in ('IX-1892', 'IX-948'):
        return 'wrong_target_amending_shadowing', f'target {t} is itself an amending-acts (thin DOCX); refs belong to the base act'
    if t == 'I-446':
        if act in ('XIV-2338', 'XIV-2445', 'XV-357'):
            return 'wrong_target_chained_amending', 'citing act amends amending acts (nested titles); instruction is inside quoted amending text'
        if act == 'XIV-2340' and str(r['from_article']) == '5':
            return 'nested_instruction_artefact', 'replacement text is itself an amendment instruction (Pakeisti 40 straipsnio...)'
        return 'pending_manual_read', 'I-446 XIV-2340 from_article 10 rows: parts 6-7 representation unresolved'
    return 'pending_manual_read', 'top-cluster manual reads done; remainder is ranked backlog'

out = []
for r in bv:
    v, reason = verdict(r)
    rec = {k: v2 for k, v2 in r.items()}
    rec['batch6_verdict'] = v
    if reason:
        rec['batch6_reason'] = reason
    out.append(rec)

counts = Counter(r['batch6_verdict'] for r in out)
print('survivors:', len(out))
for k, v in counts.most_common():
    print(f'  {k}: {v}')
pend = [r for r in out if r['batch6_verdict'] == 'pending_manual_read' and r.get('doc_verdict', '').startswith('genuine')]
print('genuine pending:', len(pend), 'top targets:', Counter(r['target_dok'] for r in pend).most_common(12))
print('genuine pending operative:', sum(1 for r in pend if r.get('operative_instruction')))
json.dump({'rows': out, 'counts': dict(counts)},
          open(os.path.join(B, 'data', 'batch6_verdicts.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('wrote data/batch6_verdicts.json; promotions: 0')
