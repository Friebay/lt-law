"""Semantic tier pilot (deterministic checks, no LLM):

1. Dead definitions: term from '(toliau – TERM)' never used again in the act.
2. Forward use: abbreviation used before its '(toliau – TERM)' definition point.
3. Duplicate definitions: same term defined 2+ times in one act with different text.
4. Impossible act dates: isigalioja < priimtas in manifest.

Output: data/semantic_pilot.json (counts + sampled candidates with contexts).
Corpus: extracted_corpus base acts (norm_text in article order).
"""
import json, os, re
from collections import Counter, defaultdict

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORPUS = os.path.join(BASE, 'extracted_corpus')
DEF_RE = re.compile(r'\(\s*toliau\s*[–—-]\s*([^()]{2,60})\)')
WORD_RE_CACHE = {}

def term_pattern(term):
    if term not in WORD_RE_CACHE:
        WORD_RE_CACHE[term] = re.compile(r'(?<![A-Za-zĄČĘĖĮŠŲŪŽ0-9])' + re.escape(term) + r'(?![A-Za-zĄČĘĖĮŠŲŪŽ0-9])')
    return WORD_RE_CACHE[term]

def norm_snippet(s):
    return re.sub(r'\s+', ' ', s).strip().lower()[:160]

def main():
    man = {}
    for l in open(os.path.join(BASE, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
        m = json.loads(l); man[m['dok_nr']] = m
    dead = []; forward = []; dupconf = []; dateflags = []
    n_acts = 0; n_defs = 0
    for fn in sorted(os.listdir(CORPUS)):
        if not fn.endswith('.json'): continue
        A = json.load(open(os.path.join(CORPUS, fn), encoding='utf-8'))
        if A.get('category') != 'base': continue
        n_acts += 1
        joined = '\n'.join(a['norm_text'] for a in A['articles'])
        defs = []  # (term_raw, pos_end, snippet_after)
        for m in DEF_RE.finditer(joined):
            term = m.group(1).strip().strip(' ,;')
            if not term or len(term) > 45 or any(ch.isdigit() for ch in term[:1]) or ',' in term or ';' in term:
                continue
            if 'toliau' in term: continue
            snippet = norm_snippet(joined[m.end():m.end()+220].split('. ')[0])
            defs.append((term, m.end(), snippet, m.start()))
        n_defs += len(defs)
        # duplicates of same normalized term
        by_term = defaultdict(list)
        for term, pend, snip, pstart in defs:
            by_term[term.lower()].append((term, pend, snip, pstart))
        for nterm, occs in by_term.items():
            if len(occs) >= 2:
                snips = {o[2] for o in occs}
                if len(snips) >= 2:
                    dupconf.append({'act': fn[:-5], 'dok_nr': A.get('dok_nr'), 'term': occs[0][0],
                                    'count': len(occs), 'snippets': [o[2][:120] for o in occs[:3]]})
        low = joined.lower()
        for term, pend, snip, pstart in defs:
            pat = term_pattern(term)
            is_abbr = term.isupper() and len(term) >= 2
            if is_abbr:
                hits = [mm.start() for mm in pat.finditer(joined)]
            else:
                hits = [mm.start() for mm in re.finditer(re.escape(term.lower()), low)]
            after = [h for h in hits if h >= pend]
            before = [h for h in hits if h < pstart]
            if len(after) == 0:
                dead.append({'act': fn[:-5], 'dok_nr': A.get('dok_nr'), 'term': term, 'hits_total': len(hits),
                             'ctx': re.sub(r'\s+', ' ', joined[max(0, pstart-140):pend+160])[:300]})
            if is_abbr and before:
                forward.append({'act': fn[:-5], 'dok_nr': A.get('dok_nr'), 'term': term,
                                'before_hits': len(before),
                                'ctx': re.sub(r'\s+', ' ', joined[max(0, before[0]-140):before[0]+160])[:300]})
        # impossible dates
        mr = man.get(A.get('dok_nr') or '')
        if mr and mr.get('priimtas') and mr.get('isigalioja') and mr['isigalioja'][:10] < mr['priimtas'][:10]:
            dateflags.append({'dok_nr': A.get('dok_nr'), 'priimtas': mr['priimtas'], 'isigalioja': mr['isigalioja'],
                              'title': (mr.get('pavadinimas') or '')[:90]})
    summary = {
        'acts_scanned': n_acts, 'definitions_found': n_defs,
        'dead_definitions': len(dead), 'forward_uses': len(forward),
        'duplicate_definition_conflicts': len(dupconf), 'impossible_dates': len(dateflags),
        'dead_sample': dead[:60], 'forward_sample': forward[:60],
        'dupconf_sample': dupconf[:60], 'dateflags_sample': dateflags[:30],
        'dead_by_act_top': Counter(d['act'] for d in dead).most_common(12),
        'dead_terms_top': Counter(d['term'] for d in dead).most_common(20),
    }
    json.dump(summary, open(os.path.join(BASE, 'data', 'semantic_pilot.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"acts={n_acts} definitions={n_defs}")
    print(f"dead={len(dead)} forward={len(forward)} dup_conflicts={len(dupconf)} impossible_dates={len(dateflags)}")
    print('dead terms top:', summary['dead_terms_top'][:10])
    print('wrote data/semantic_pilot.json')

if __name__ == '__main__':
    main()
