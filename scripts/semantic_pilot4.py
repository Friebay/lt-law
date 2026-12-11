"""Semantic pilot v4 (Workstream B): simplemma lemmas + tail-normalised keys.

v3 precision sample was ~67% (20/30 manual). Failure classes addressed here:
- disjunctive aliases ("VTEK arba Komisija" used as bare "VTEK"/"Komisija"):
  split on ' arba ' and match any alternative;
- non-contiguous uses ("pradinis būsto kredito įnašas" for "pradinis įnašas",
  "prašymų ... nagrinėjimą" with inserted clause): in-order subsequence match
  within a window (seq_len + 5 tokens);
- adjective gender lemma splits (integracinė/integracinis) and simplemma OOV
  gaps (audito, uosto unchanged): match key = tail-stripped folded lemma
  (strip one trailing inflectional cluster), applied symmetrically.
Everything else as v3 (arts 1-3 split, sentence-aligned duplicates, deadline
arithmetic vs manifest priimtas). Output: data/semantic_pilot4.json.
Requires: pip install simplemma (lt data).
"""
import json, os, re
from bisect import bisect_right
from collections import Counter, defaultdict

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORPUS = os.path.join(BASE, 'extracted_corpus')
from simplemma import lemmatize as _lem

_cache = {}
def lemma(tok):
    t = tok.lower()
    v = _cache.get(t)
    if v is None:
        try:
            v = _lem(t, lang='lt')
        except Exception:
            v = t
        _cache[t] = v
    return v

DEF_RE = re.compile(r'\(\s*toliau\s*[–—-]\s*([^()]{2,60})\)')
TOK_RE = re.compile(r'[A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž]+')
MONTHS = {'sausio': 1, 'vasario': 2, 'kovo': 3, 'balandžio': 4, 'gegužės': 5,
          'birželio': 6, 'liepos': 7, 'rugpjūčio': 8, 'rugsėjo': 9, 'spalio': 10,
          'lapkričio': 11, 'gruodžio': 12}
ENTRY_RE = re.compile(r'įsigalioja\s+(?:nuo\s+)?(\d{4})\s+m\.\s+(\w+)\s+(\d{1,2})\s+d\.')

FOLD = str.maketrans({'ą': 'a', 'ę': 'e', 'į': 'i', 'ų': 'u', 'ū': 'u',
                      'š': 's', 'ž': 'z', 'č': 'c', 'ė': 'e'})
TAIL_RE = re.compile(r'(ais|iais|oms|iems|is|as|us|ys|ų|ą|ę|ė|a|o|i|e|u)$')

def key_of(tok_lemma):
    k = tok_lemma.lower().translate(FOLD)
    for _ in range(2):  # iterative: 'institucinis' -> 'institucini' -> 'institucin'
        k2 = TAIL_RE.sub('', k)
        if k2 == k or len(k2) < 3:
            break
        k = k2
    return k

def find_seq(tokens, seq):
    """Contiguous exact match (kept for hits_total comparability)."""
    if not seq:
        return []
    out = []
    n = len(seq)
    for i in range(len(tokens) - n + 1):
        if tokens[i:i + n] == seq:
            out.append(i)
    return out

def find_window(keys, seq):
    """In-order subsequence match within window len(seq)+5; return start idxs."""
    if not seq:
        return []
    n = len(keys)
    w = len(seq) + 5
    out = []
    for i in range(n):
        if keys[i] != seq[0]:
            continue
        j, k = i, 1
        while k < len(seq) and j + 1 < min(n, i + w):
            j += 1
            if keys[j] == seq[k]:
                k += 1
        if k == len(seq):
            out.append(i)
    return out

def term_alternatives(term):
    """Disjunctive aliases: 'X arba Y' -> [['x'], ['y']] lemma-key seqs."""
    parts = re.split(r'\s+arba\s+', term)
    return [[key_of(lemma(t)) for t in TOK_RE.findall(p.lower())] for p in parts]

# surface tail-strip mode as fallback (simplemma dictionary ambiguity:
# uosto->'uostyti', mažoms->'mažesnis'): match if EITHER mode hits.
SURF_RE = re.compile(r'(iems|oms|ems|ams|ais|ias|ies|is|as|us|ys|os|es|ai|ms|ę|ė|a|o|i|e|u|ą)$')

def surfkey(tok):
    k = tok.lower().translate(FOLD)
    for _ in range(2):
        k2 = SURF_RE.sub('', k)
        if k2 == k or len(k2) < 3:
            break
        k = k2
    return k

def stem_alternatives(term):
    parts = re.split(r'\s+arba\s+', term)
    return [[surfkey(t) for t in TOK_RE.findall(p.lower())] for p in parts]

def sentence_at(text, pos):
    start = max(text.rfind('. ', 0, pos), text.rfind('.\n', 0, pos)) + 1
    end_candidates = [i for i in (text.find('. ', pos), text.find('.\n', pos)) if i != -1]
    end = (min(end_candidates) + 1) if end_candidates else len(text)
    return text[start:end].strip()

def main():
    man = {}
    for l in open(os.path.join(BASE, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
        m = json.loads(l)
        man[m['dok_nr']] = m
    dead, dead123, forward, dup_groups, date_cands = [], [], [], [], []
    n_acts = n_defs = n_defs123 = 0
    for fn in sorted(os.listdir(CORPUS)):
        if not fn.endswith('.json'):
            continue
        A = json.load(open(os.path.join(CORPUS, fn), encoding='utf-8'))
        if A.get('category') != 'base':
            continue
        n_acts += 1
        dok = A.get('dok_nr') or fn[:-5]
        # joined text with per-article spans (for definitions-article restriction)
        spans = []
        parts = []
        off = 0
        for a in A['articles']:
            spans.append((off, off + len(a['norm_text']), a['key']))
            parts.append(a['norm_text'])
            off += len(a['norm_text']) + 1
        joined = '\n'.join(parts)
        toks = TOK_RE.findall(joined)
        lemmas = [lemma(t) for t in toks]
        keys = [key_of(lm) for lm in lemmas]
        skeys = [surfkey(t) for t in toks]
        tok_starts = [m.start() for m in TOK_RE.finditer(joined)]
        defs = []
        for m in DEF_RE.finditer(joined):
            term = m.group(1).strip().strip(' ,;')
            if not term or len(term) > 45 or ',' in term or ';' in term or 'toliau' in term:
                continue
            seq = [lemma(t) for t in TOK_RE.findall(term.lower())]
            if not seq:
                continue
            art_key = next((k for s, e, k in spans if s <= m.start() < e), '?')
            base_no = int(re.match(r'\d+', str(art_key)).group()) if re.match(r'\d+', str(art_key)) else None
            sent = sentence_at(joined, m.start())
            defs.append({'term': term, 'seq': seq, 'mstart': m.start(), 'mend': m.end(),
                         'art': art_key, 'base_no': base_no, 'sentence': sent})
        n_defs += len(defs)
        defs123 = [d for d in defs if d['base_no'] in (1, 2, 3)]
        n_defs123 += len(defs123)
        in123 = {id(d) for d in defs123}
        for d in defs:
            seq = d['seq']
            hits = find_seq(lemmas, seq)
            def_tok = bisect_right(tok_starts, d['mstart']) - 1
            after = [h for h in hits if tok_starts[h] >= d['mend']]
            # v4: window match on tail-normalised keys, any disjunctive alternative
            after_win = []
            for alt in term_alternatives(d['term']):
                if alt:
                    after_win += [h for h in find_window(keys, alt) if tok_starts[h] >= d['mend']]
            for alt in stem_alternatives(d['term']):
                if alt:
                    after_win += [h for h in find_window(skeys, alt) if tok_starts[h] >= d['mend']]
            after = after_win if after_win else after
            before = [h for h in hits if h < def_tok]
            ctx = re.sub(r'\s+', ' ', joined[max(0, d['mstart'] - 120):d['mstart'] + 180])[:300]
            rec = {'act': fn[:-5], 'dok_nr': dok, 'term': d['term'], 'art': d['art'],
                   'hits_total': len(hits), 'ctx': ctx}
            if not after:
                dead.append(rec)
                if id(d) in in123:
                    dead123.append(rec)
            if before and len(d['term']) >= 2 and d['term'].upper() == d['term']:
                fwd = [h for h in before if not (def_tok - len(seq) - 2 <= h <= def_tok)]
                if fwd:
                    forward.append({'act': fn[:-5], 'dok_nr': dok, 'term': d['term'],
                                    'before_hits': len(fwd), 'ctx': ctx})
        # duplicate definitions (same act, same lemma term, differing sentences)
        byseq = defaultdict(list)
        for d in defs:
            byseq[tuple(d['seq'])].append(d)
        for seq, ds in byseq.items():
            if len(ds) < 2:
                continue
            def sent_lemmas(s):
                return {lemma(t) for t in TOK_RE.findall(s.lower())} - set(seq) - {'toliau'}
            sets = [sent_lemmas(d['sentence']) for d in ds]
            conflict = False
            for i in range(len(sets)):
                for j in range(i + 1, len(sets)):
                    inter = len(sets[i] & sets[j])
                    union = len(sets[i] | sets[j]) or 1
                    if inter / union < 0.5:
                        conflict = True
            if conflict:
                dup_groups.append({'act': fn[:-5], 'dok_nr': dok, 'term': ds[0]['term'],
                                   'count': len(ds),
                                   'sentences': [re.sub(r'\s+', ' ', d['sentence'])[:240] for d in ds]})
        # deadline arithmetic: entry dates in text vs adoption (priimtas)
        priimtas = (man.get(dok) or {}).get('priimtas')
        if priimtas:
            for m in ENTRY_RE.finditer(joined):
                mon = MONTHS.get(m.group(2).lower())
                if not mon:
                    continue
                entry = f"{m.group(1)}-{mon:02d}-{int(m.group(3)):02d}"
                if entry < priimtas[:10]:
                    date_cands.append({'act': fn[:-5], 'dok_nr': dok, 'priimtas': priimtas[:10],
                                       'entry': entry,
                                       'ctx': re.sub(r'\s+', ' ', joined[max(0, m.start() - 100):m.start() + 120])[:260]})
    summary = {
        'acts_scanned': n_acts, 'definitions_found': n_defs, 'definitions_arts1_3': n_defs123,
        'dead_definitions_lemma': len(dead), 'dead_definitions_lemma_arts1_3': len(dead123),
        'forward_uses_lemma': len(forward), 'duplicate_definition_groups': len(dup_groups),
        'entry_before_adoption_candidates': len(date_cands),
        'dead_sample': dead[:80], 'dead123_sample': dead123[:80],
        'dead_all': dead, 'dead123_all': dead123,
        'dead_terms_top': Counter(d['term'] for d in dead).most_common(20),
        'dead123_terms_top': Counter(d['term'] for d in dead123).most_common(20),
        'forward_sample': forward[:40], 'duplicate_groups': dup_groups[:30],
        'date_candidates': date_cands[:60],
    }
    json.dump(summary, open(os.path.join(BASE, 'data', 'semantic_pilot4.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f"acts={n_acts} defs={n_defs} defs123={n_defs123} dead={len(dead)} dead123={len(dead123)} "
          f"forward={len(forward)} dup={len(dup_groups)} date_cands={len(date_cands)}")
    print('dead123 terms top:', summary['dead123_terms_top'][:10])
    print('date candidates:', [(c['dok_nr'], c['priimtas'], c['entry']) for c in date_cands[:15]])
    print('wrote data/semantic_pilot4.json')

if __name__ == '__main__':
    main()
