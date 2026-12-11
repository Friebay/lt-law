"""Step 2 resolver v1.
Resolves references extracted from the 9 sample codes (extracted_v1/*.json):
- sample-code targets: provision/part/point existence in current edition (+ repealed-placeholder class)
- other-law targets: TAR index lookup (dok_nr > quoted title > fuzzy title), act-level temporal check
- EU / Constitution: classified, EU not validated, Konstitucija article range 1..148
Temporal note: act-level reference date = referencing act's suvestinė edition start.
Provision-at-date (historical editions) is deferred to Step 2b.
"""
import json, re, os, sys
from collections import Counter, defaultdict
from datetime import date

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_epath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extractor.py')
src = open(_epath, encoding='utf-8').read().split("if __name__ == '__main__':")[0]
ns = {'__file__': _epath}; exec(src, ns)
classify_at = ns['classify_at']; sentence_start = ns['sentence_start']; ACTS = ns['ACTS']

def parse_date(s):
    if not s: return None
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', str(s).strip())
    if not m: return None
    try: return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError: return None

def ed_start(act_json):
    suv = act_json['guards'].get('suvestine') or ''
    m = re.search(r'nuo\s+(\d{4}-\d{2}-\d{2})', suv)
    return parse_date(m.group(1)) if m else None

# ---------- TAR index ----------
STOP = {'lietuv', 'republik', 'lr'}
ENDINGS = ['iams', 'iems', 'ais', 'ais', 'ių', 'os', 'io', 'ui', 'us', 'is', 'as', 'es', 'ai', 'ų', 'ą', 'ę', 'o', 'a', 'i', 'u']
def stem(tok):
    tok = tok.lower().strip('„“"”\'()[],.;:')
    if len(tok) <= 4: return tok
    for e in ENDINGS:
        if tok.endswith(e) and len(tok) - len(e) >= 4:
            return tok[:-len(e)]
    return tok
def tokens_stem(text):
    return [stem(t) for t in re.findall(r'[A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž]+', text or '')]
def content_stems(text):
    return {t for t in tokens_stem(text) if t not in STOP and len(t) >= 4}
def raw_tokens(text):
    return set(re.findall(r'[A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž]+', (text or '').lower()))

def base_title(pavadinimas):
    t = (pavadinimas or '').strip()
    t = re.sub(r'(?i)^Lietuvos Respublikos\s+', '', t)
    t = re.sub(r'\s+patvirtinimo.*$', '', t)
    t = re.sub(r'\s+pakeitimo.*$', '', t)
    return t

class TarIndex:
    def __init__(self, path):
        self.rows = []
        self.by_dok_nr = defaultdict(list)
        self.by_id = {}
        self.by_title_stems = []  # (stems, row, is_amending)
        if os.path.exists(path):
            for line in open(path, encoding='utf-8'):
                line = line.strip()
                if not line: continue
                try: r = json.loads(line)
                except Exception: continue
                self.rows.append(r)
                did = r.get('dokumento_id')
                if did: self.by_id[did] = r
                nr = (r.get('atv_dok_nr') or '').strip().upper()
                if nr: self.by_dok_nr[nr].append(r)
                title = r.get('pavadinimas') or ''
                bt = base_title(title)
                stems = content_stems(bt)
                if stems:
                    amending = bool(re.search(r'pakeitimo|papildymo|pripažinimo netekusiu', title))
                    self.by_title_stems.append((stems, r, amending))
        # inverted stem index for fast fuzzy lookup (candidate generation)
        self.stem_rows = defaultdict(list)
        for i, (stems, r, amending) in enumerate(self.by_title_stems):
            for s in stems: self.stem_rows[s].append(i)
        self._lookup_cache = {}
        print(f'TAR index: {len(self.rows)} rows, {len(self.by_dok_nr)} dok_nr keys, {len(self.stem_rows)} stems')

    def lookup(self, dok_nr, quoted_title, phrase, ref_date=None):
        key = (dok_nr, quoted_title, phrase, ref_date.isoformat() if ref_date else None)
        if key in self._lookup_cache: return self._lookup_cache[key]
        res = self._lookup_inner(dok_nr, quoted_title, phrase, ref_date)
        self._lookup_cache[key] = res
        return res

    def _lookup_inner(self, dok_nr, quoted_title, phrase, ref_date=None):
        # temporal bonus: prefer the act in force AT the reference date (duplicate titles:
        # e.g. Energetikos įstatymas I-828 repealed 2002 vs IX-884 in force since 2002).
        def tbonus(r):
            if ref_date is None: return 0
            di = parse_date(r.get('isigalioja')); dn = parse_date(r.get('negalioja'))
            if di and ref_date < di: return -10
            if dn and dn <= ref_date: return -10
            if di or dn: return 10
            if (r.get('galioj_busena') or '').lower() == 'galioja': return 5
            if (r.get('galioj_busena') or '').lower() == 'negalioja': return -5
            return 0
        # 1) document number
        if dok_nr:
            cands = self.by_dok_nr.get(dok_nr.upper(), [])
            if cands:
                # prefer Įstatymas/Kodeksas rusis and phrase overlap
                def score(r):
                    s = 0
                    if (r.get('rusis') or '') in ('Įstatymas', 'Konstitucinis įstatymas'): s += 2
                    if phrase:
                        s += len(content_stems(phrase) & content_stems(r.get('pavadinimas') or ''))
                        # raw-token tie-breaker (stem-identical titles differ in word forms,
                        # e.g. "bankų įstatymas" vs "Lietuvos banko įstatymas")
                        s += 0.5 * len(raw_tokens(phrase) & raw_tokens(r.get('pavadinimas') or ''))
                    return s + tbonus(r)
                return max(cands, key=score), 'dok_nr'
        # 2) quoted title exact-ish (token subset both ways), then fuzzy phrase suffixes
        attempts = []
        if quoted_title: attempts.append((quoted_title, 'quoted_title'))
        if phrase:
            toks = phrase.split()
            attempts.append((phrase, 'fuzzy_title'))
            for n in range(min(6, len(toks)), 0, -1):
                attempts.append((' '.join(toks[-n:]), 'fuzzy_title'))
        best = None; best_score = -1; best_how = None
        for text, how in attempts:
            if not text: continue
            want = content_stems(text)
            if len(want) < 2: continue
            # candidates via inverted index: rows containing either of the two rarest
            # want stems (superset matches contain all want stems; subset matches
            # contain at least one -- two stems covers virtually all jac>=0.5 cases)
            sts = sorted(want, key=lambda s: len(self.stem_rows.get(s, ())))
            cand = set()
            for s in sts[:2]: cand.update(self.stem_rows.get(s, ()))
            for ci in sorted(cand):
                stems, r, amending = self.by_title_stems[ci]
                if not (want <= stems or stems <= want): continue
                inter = len(want & stems); union = len(want | stems)
                jac = inter / union if union else 0
                if jac < 0.5: continue
                rusis_bonus = 5 if (r.get('rusis') or '') in ('Įstatymas', 'Konstitucinis įstatymas', 'Kodeksas') else 0
                # implementation acts ("Dėl X įgyvendinimo") shadow base acts in fuzzy ties
                del_bonus = -5 if (r.get('pavadinimas') or '').startswith('Dėl ') else 0
                # raw-token overlap breaks stem-identical ties (banko/bankų):
                # 0.5/token stays below the -3 amending penalty, so it cannot
                # flip a base act to its amending act.
                raw_bonus = 0.5 * len(raw_tokens(text) & raw_tokens(r.get('pavadinimas') or ''))
                score = jac * 10 - (3 if amending else 0) - abs(len(stems) - len(want)) * 0.1 + tbonus(r) + rusis_bonus + del_bonus + raw_bonus
                if score > best_score: best_score = score; best = r; best_how = how
        if best: return best, best_how
        return None, None

DOKNR_RE = re.compile(r'\b(?:XIV|XV|IX|XI|XII|XIII|VIII|VII|VI|III|IV|II|I)-\d{1,4}\b')
def identifiers(seg):
    low = seg.lower()
    dok = None
    ms = DOKNR_RE.findall(seg)
    if ms: dok = ms[-1]
    q = None
    m = re.search(r'„([^“]{4,})“', seg)
    if m: q = m.group(1)
    # title phrase: last <=9 tokens before final įstatymo/kodekso head word.
    # Commas may occur INSIDE titles ("Asmens duomenų, tvarkomų teisėsaugos ... tikslais,
    # įstatymas") -- do not stop at commas; stop at ';' ':' '(' or a quote-opening token.
    phrase = None
    m2 = None
    for mm in re.finditer(r'įstatymo|įstatymu|kodekso|kodeksą|kodeksui', low):
        m2 = mm
    if m2:
        head = 'kodeksas' if 'kodeks' in m2.group(0) else 'įstatymas'
        before = seg[:m2.start()]
        toks = before.split()
        picked = []
        for tok in reversed(toks):
            clean = tok.strip('„“"')
            if tok.endswith((';', ':')) or clean.startswith('(') or len(picked) >= 9:
                break
            picked.append(clean.strip(',;:'))
        picked.reverse()
        # drop leading filler if phrase still long
        while picked and picked[0].lower() in ('pagal', 'nustatytos', 'nurodytos', 'numatytos', 'pagal'):
            picked.pop(0)
        phrase = (' '.join(picked) + ' ' + head).strip() if picked else head
    return dok, q, phrase

# ---------- provision helpers ----------
def part_regions(norm_text):
    """Split article norm_text into part regions by sequential 'N.' markers (inline scan)."""
    marks = []
    exp = 1
    for m in re.finditer(r'(?<![\d.])(\d{1,2})\s*\.\s+[A-ZĄČĘĖĮŠŲŪŽ]', norm_text):
        if int(m.group(1)) == exp:
            marks.append((exp, m.start())); exp += 1
    regions = {}
    for i, (pn, st) in enumerate(marks):
        en = marks[i+1][1] if i+1 < len(marks) else len(norm_text)
        regions[str(pn)] = norm_text[st:en]
    return regions

def points_in(region):
    pts = set(); exp = 1
    for m in re.finditer(r'(?<![\d.])(\d{1,2})\)\s', region):
        if int(m.group(1)) == exp: pts.add(str(exp)); exp += 1
    return pts

# ---------- main resolution ----------
def main():
    sample = {}
    for a in ACTS:
        sample[a] = json.load(open(os.path.join(BASE, 'extracted_v1', a + '.json'), encoding='utf-8'))
    idx = TarIndex(os.path.join(BASE, 'tar_index.jsonl'))
    artsets = {a: {x['key']: x for x in sample[a]['articles']} for a in ACTS}
    ed_dates = {a: ed_start(sample[a]) for a in ACTS}
    print('edition starts:', {a: str(d) for a, d in ed_dates.items()})

    REF_RE = ns['REF_RE']
    RANGE_RE = re.compile(r'(?<![\d.])(\d+(?:\.\d+)?)(?:-(\d{1,2}))?\s*[–—\u2010-\u2015\u2212]\s*(\d+(?:\.\d+)?)(?:-(\d{1,2}))?\s+straipsni')
    PART_RE = re.compile(r'\s+(\d+)(?:-(\d+))?\s+(?:dalies|dalyje|dalis|dalį)\b')
    POINT_RE = re.compile(r'\s+(\d+)\s*punkto\b')
    LIST_RE = re.compile(r'(?<![\d.])((?:\d+(?:\.\d+)?(?:-\d{1,2})?\s*,\s*)+(?:ir\s+)?\d+(?:\.\d+)?(?:-\d{1,2})?)\s+straipsni(?:ų|ai|uose|ius)\b')
    PAIR_RE = re.compile(r'(?<![\d.])(\d+(?:\.\d+)?(?:-\d{1,2})?)\s+ir\s+(\d+(?:\.\d+)?(?:-\d{1,2})?)\s+straipsni(?:ų|ai|uose)\b')

    results = []
    for a in ACTS:
        ref_date = ed_dates[a]
        for art in sample[a]['articles']:
            s = art['norm_text']
            occ = []  # (start, end, kind, payload)
            masked = list(s)
            for m in RANGE_RE.finditer(s):
                occ.append((m.start(), m.end(), 'range', (m.group(1), m.group(2), m.group(3), m.group(4))))
                for i in range(m.start(), m.end()): masked[i] = ' '
            sm = ''.join(masked)
            # lists on masked text (members not yet single-counted)
            list_spans = []
            for m in LIST_RE.finditer(sm):
                mems = []
                for part_ in m.group(1).split(','):
                    part_ = re.sub(r'^\s*ir\s+', '', part_).strip()
                    mm = re.match(r'(\d+(?:\.\d+)?)(?:-(\d{1,2}))?$', part_)
                    if mm: mems.append(f"{mm.group(1)}-{mm.group(2)}" if mm.group(2) else mm.group(1))
                if len(mems) >= 2:
                    occ.append((m.start(), m.end(), 'list', mems)); list_spans.append((m.start(), m.end()))
            for m in PAIR_RE.finditer(sm):
                if any(st <= m.start() < en for st, en in list_spans): continue
                if any(st <= m.start() < en for st, en in [(o[0], o[1]) for o in occ if o[2] == 'range']): continue
                occ.append((m.start(), m.end(), 'pair', [m.group(1), m.group(2)])); list_spans.append((m.start(), m.end()))
            single_spans = list_spans + [(o[0], o[1]) for o in occ if o[2] == 'range']
            for m in REF_RE.finditer(sm):
                if any(st <= m.start() < en for st, en in single_spans): continue
                key = f"{m.group(1)}-{m.group(2)}" if m.group(2) else m.group(1)
                occ.append((m.start(), m.end(), 'single', [key]))
            occ.sort()
            for st, en, kind, payload in occ:
                target = classify_at(s, st, a)
                # part / point after the whole reference phrase
                tail = s[en:en+130]
                pm = PART_RE.match(s, en); part = None
                if pm: part = f"{pm.group(1)}-{pm.group(2)}" if pm.group(2) else pm.group(1)
                pts = []
                ptm = POINT_RE.match(s, en + (pm.end()-en if pm else 0) if pm else en)
                if ptm: pts = [ptm.group(1)]
                seg = s[sentence_start(s, st):st]
                ctx = re.sub(r'\s+', ' ', s[max(0, st-110):en+50])
                rec = {'from_act': a, 'from_article': art['key'], 'kind': kind, 'ref': payload,
                       'target_class': target, 'part': part, 'points': pts, 'ctx': ctx}
                if target == 'KONST':
                    ok = all((re.match(r'\d+', k) and 1 <= int(re.match(r'\d+', k).group(0)) <= 148) for k in payload if re.match(r'\d+', k))
                    rec['result'] = 'ok_constitution_range' if ok else 'broken_constitution_range'
                elif target == 'EU':
                    m_eu = re.search(r'(\d{4}/\d+|Nr\.\s*\d+/\d+)', seg)
                    rec['eu_id'] = m_eu.group(1) if m_eu else None
                    rec['result'] = 'eu_external'
                elif target in ACTS:
                    res_all = True
                    if kind == 'range':
                        g1, g2, g3, g4 = payload
                        keys = [f'{g1}-{g2}' if g2 else g1, f'{g3}-{g4}' if g4 else g3]
                    else:
                        keys = payload
                    for k in keys:
                        tgt = artsets[target].get(k)
                        if tgt is None:
                            rec['result'] = 'broken_provision_missing'; res_all = False; break
                        if tgt.get('repealed_placeholder'):
                            rec['result'] = 'broken_provision_repealed_placeholder'; res_all = False; break
                        if part:
                            regions = part_regions(tgt['norm_text'])
                            base_part = part.split('-')[0]
                            if part not in tgt.get('parts_para_starts', []) and part not in regions and base_part not in regions:
                                # sub-part (e.g. 2-1) forms: check base part exists, else bad
                                if base_part not in regions and not tgt.get('parts_para_starts'):
                                    rec['result'] = 'part_bad'; res_all = False; break
                            if pts:
                                region = regions.get(base_part) or regions.get(part) or ''
                                have = points_in(region) if region else set()
                                if have and not all(p in have for p in pts):
                                    rec['result'] = 'point_bad'; res_all = False; break
                    if res_all: rec['result'] = 'ok_current'
                elif target == 'OTHERLAW':
                    dok, quoted, phrase = identifiers(seg)
                    rec['identifiers'] = {'dok_nr': dok, 'quoted': quoted, 'phrase': phrase}
                    row, how = idx.lookup(dok, quoted, phrase, ref_date=ref_date)
                    if row is None:
                        rec['result'] = 'unresolved_otherlaw'
                        rec['lookup_how'] = how
                    else:
                        rec['lookup_how'] = how
                        rec['target_act'] = {'dokumento_id': row.get('dokumento_id'), 'pavadinimas': row.get('pavadinimas'),
                                             'atv_dok_nr': row.get('atv_dok_nr'), 'rusis': row.get('rusis'),
                                             'galioj_busena': row.get('galioj_busena'),
                                             'isigalioja': row.get('isigalioja'), 'negalioja': row.get('negalioja')}
                        di = parse_date(row.get('isigalioja')); dn = parse_date(row.get('negalioja'))
                        if ref_date and di and ref_date < di: rec['result'] = 'resolved_not_yet_in_force'
                        elif ref_date and dn and dn <= ref_date: rec['result'] = 'BROKEN_ACT_repealed_before_refdate'
                        elif di or dn: rec['result'] = 'resolved_in_force_at_refdate'
                        elif (row.get('galioj_busena') or '').lower() == 'galioja': rec['result'] = 'resolved_in_force_at_refdate'
                        elif (row.get('galioj_busena') or '').lower() == 'negalioja': rec['result'] = 'BROKEN_ACT_repealed_unknown_date'
                        else: rec['result'] = 'resolved_unknown_dates'
                else:
                    rec['result'] = 'unclassified'
                results.append(rec)
    counts = Counter(r['result'] for r in results)
    print('\n=== resolver results ===')
    for k, c in counts.most_common(): print(f'  {k}: {c}')
    print(f'total ref occurrences (single/range/list-expanded as occurrences): {len(results)}')
    for r in results:
        if r['result'].startswith('BROKEN') or r['result'] in ('broken_provision_missing', 'broken_provision_repealed_placeholder', 'part_bad', 'point_bad', 'broken_constitution_range'):
            print('FLAG', r['result'], r['from_act'], 'art', r['from_article'], '->', r['target_class'], r['ref'], 'part', r.get('part'), 'pts', r.get('points'), '|', r['ctx'][:200])
    unres = [r for r in results if r['result'] == 'unresolved_otherlaw']
    print(f'\nunresolved otherlaw: {len(unres)}')
    for r in unres[:25]:
        print('  UNRES', r['from_act'], 'art', r['from_article'], r['ref'], r.get('identifiers'), '|', r['ctx'][:170])
    json.dump(results, open(os.path.join(BASE, 'resolver_v1_results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\nwrote resolver_v1_results.json')

if __name__ == '__main__':
    main()
