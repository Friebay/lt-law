"""Batch 2 triage: reclassify genuine_absent/part_absent rows vs edition AT ADOPTION date.

Filters (learned in batch 1): exists-at-adoption, same-law creation, repealer/entry/
bibliography context, unnumbered-article convention, thin-edition unreliability,
wrong-target suspicion (cited name stems vs target title). Outputs ranked survivors
to data/batch2_triage.json. Hand-verify top stratum afterwards via batch1_verify pattern.
"""
import json, os, re
from collections import Counter

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def find(rel):
    for cand in [os.path.join(BASE, rel), os.path.join(os.path.dirname(BASE), rel)]:
        if os.path.exists(cand): return cand
    return os.path.join(BASE, rel)

_rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resolver.py')
rsrc = open(_rp, encoding='utf-8').read().rsplit("\nif __name__", 1)[0]
rns = {'__file__': _rp}; exec(rsrc, rns)
identifiers = rns['identifiers']; content_stems = rns['content_stems']

def d10(s): return (s or '')[:10] or None

def main():
    suv = json.load(open(find('suvestine_targets.json'), encoding='utf-8'))
    cand2id = json.load(open(os.path.join(BASE, 'data', 'candidate_targets.json'), encoding='utf-8'))
    man = {}
    for l in open(os.path.join(BASE, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
        m = json.loads(l); man[m['dok_nr']] = m
    temporal = json.load(open(find('temporal_results.json'), encoding='utf-8'))['rows']
    rows = [r for r in temporal if r['temporal_class'] in ('genuine_absent_at_date', 'genuine_part_absent_at_date')]
    print('input rows:', len(rows))
    maxn = {did: max((len(e['articles']) for e in eds), default=0) for did, eds in suv.items()}
    # citing act texts cache (for same-law + sentence checks)
    citing_cache = {}
    def citing_text(act):
        if act in citing_cache: return citing_cache[act]
        p = os.path.join(BASE, 'extracted_corpus', act + '.json')
        txt = ''
        if os.path.exists(p):
            A = json.load(open(p, encoding='utf-8'))
            txt = '\n'.join(a['norm_text'] for a in A['articles'])
        citing_cache[act] = txt
        return txt
    out = []
    for r in rows:
        rec = dict(r)
        mrow = man.get(r.get('dok_nr')) or {}
        priimtas = d10(mrow.get('priimtas')); isig = d10(mrow.get('isigalioja'))
        adopt = priimtas or isig
        rec['adopt_date'] = adopt
        ctx_low = (r.get('ctx') or '').lower()
        if 'pripažinti netekus' in ctx_low:
            rec['triage'] = 'repealer_context'; out.append(rec); continue
        if 'žin.,' in (r.get('ctx') or ''):
            rec['triage'] = 'bibliography'; out.append(rec); continue
        if 'įsigalioja' in ctx_low and 'išskyrus' in ctx_low:
            rec['triage'] = 'entry_into_force_list'; out.append(rec); continue
        # same-law creation
        alltext = citing_text(r['act'])
        created = any(re.search(r'[Pp]apildyti[^\n]{0,140}' + re.escape(k) + r'(?![\d\-])', alltext) for k in r['keys'])
        rec['same_law_created'] = created
        did = r.get('target_did') or cand2id.get(r.get('target_dok'))
        eds = suv.get(did) if did else None
        if not eds:
            rec['triage'] = 'no_target_table'; out.append(rec); continue
        ed = None
        for e in eds:
            f, t = d10(e.get('from')), d10(e.get('to'))
            if adopt and (not f or f <= adopt) and (not t or adopt <= t):
                ed = e
        if ed is None:
            rec['triage'] = 'no_edition_at_adoption'; out.append(rec); continue
        rec['adoption_edition_from'] = ed.get('from')
        if not ed.get('articles') or (maxn.get(did, 0) >= 10 and len(ed['articles']) < 0.5 * maxn[did]):
            rec['triage'] = 'unreliable_thin_edition'; out.append(rec); continue
        # absence at adoption?
        absent_keys = [k for k in r['keys'] if k not in ed['articles']]
        if not absent_keys and not r.get('part'):
            rec['triage'] = 'exists_at_adoption'; out.append(rec); continue
        if r.get('part') and not absent_keys:
            a = ed['articles'].get(r['keys'][0]) if r['keys'] else None
            if a is not None and not a.get('parts'):
                rec['triage'] = 'unnumbered_article_convention'; out.append(rec); continue
            if a is not None and r['part'] in a.get('parts', []):
                rec['triage'] = 'exists_at_adoption'; out.append(rec); continue
            rec['triage'] = 'survivor_part_absent_at_adoption'
        else:
            rec['triage'] = 'survivor_absent_at_adoption'
        if created:
            rec['triage'] = 'same_law_created_' + rec['triage']
        # wrong-target suspicion: cited name stems vs target title stems
        try:
            dok2, quoted, phrase = identifiers(r.get('ctx') or '')
            ttitle = (man.get(r.get('target_dok')) or {}).get('pavadinimas', '')
            if phrase:
                want = content_stems(phrase); tstems = content_stems(ttitle)
                if want and tstems:
                    inter = len(want & tstems); union = len(want | tstems)
                    rec['name_overlap'] = round(inter / union, 2) if union else 0
                    if rec['name_overlap'] < 0.34:
                        rec['triage'] = 'suspect_wrong_target'
        except Exception:
            pass
        rec['operative_instruction'] = bool(re.search(r'(Pakeisti|Papildyti|Išbraukti|Pripažinti)', r.get('ctx') or ''))
        out.append(rec)
    counts = Counter(r['triage'] for r in out)
    print('triage counts:')
    for k, c in counts.most_common(): print(f'  {k}: {c}')
    survivors = [r for r in out if r['triage'].startswith('survivor')]
    survivors.sort(key=lambda r: (not r.get('operative_instruction'), r.get('target_dok') or '', r.get('act') or ''))
    print(f'\nsurvivors: {len(survivors)}; top 40:')
    for r in survivors[:40]:
        print(f"  {r['triage']} | {r['act']} (priimtas {r.get('adopt_date')}) art{r['from_article']} -> {r['target_dok']} {r['keys']} part={r.get('part')} instr={r.get('operative_instruction')} overlap={r.get('name_overlap')} | {(r.get('ctx') or '')[:130]}")
    json.dump({'rows': out, 'counts': dict(counts)}, open(os.path.join(BASE, 'data', 'batch2_triage.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\nwrote data/batch2_triage.json')

if __name__ == '__main__':
    main()
