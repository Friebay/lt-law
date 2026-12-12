"""Lithuanian code extractor v1 (sample, 9 acts).
Source: official e-TAR current-edition DOCX (actualedition/MSO2010_DOCX).
Guards adapted from Yiin/lt-teises-aktai issue #2 + official cross-checks.
"""
import zipfile, re, os, json
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ACTS = ['CK', 'BK', 'BPK', 'CPK', 'DK', 'ANK', 'ABTI', 'KEL', 'VVT']
TAR_ID = {
 'CK': 'TAR.8A39C83848CB', 'BK': 'TAR.2B866DFF7D43', 'BPK': 'TAR.EC588C321777',
 'CPK': 'TAR.2E7C18F61454', 'ABTI': 'TAR.67B5099C5848',
 'DK': 'f6d686707e7011e6b969d7ae07280e89', 'ANK': '4ebe66c0262311e5bf92d6af3f6a2e8b',
 'KEL': 'TAR.65AD818F5F9C', 'VVT': 'TAR.DEBA0718FB0F',
}
COMMENTARY = [p.lower() for p in [
 'Neturiu faktinio teisės akto teksto', 'Jūs suteikėte aprašymą', 'search/replace',
 'Full law text with all amendments applied', '[object Promise]', 'As an AI',
 'I cannot provide', 'here is the amended text', 'the provided text already contains',
]]
FOOTNOTE_STARTERS = (
 'straipsnio pakeitimai', 'straipsnio dalies pakeitimai', 'straipsnio punkto pakeitimai',
 'straipsnio dalies numeracijos pakeitimas', 'straipsnio punkto numeracijos pakeitimas',
 'papildyta straipsniu', 'papildyta straipsnio dalimi', 'papildyta straipsnio punktu',
 'pakeistas straipsnio punktas', 'pakeista straipsnio dalis', 'pakeistas straipsnis',
 'kodeksas papildytas straipsniu', 'įstatymas papildytas straipsniu',
 'pripažintas netekusiu galios', 'straipsnis pripažintas netekusiu galios',
 'tar pastaba',
)

def read_paras(name):
    z = zipfile.ZipFile(os.path.join(BASE, 'formats', name + '.docx'))
    root = ET.fromstring(z.read('word/document.xml'))
    paras = []
    for p in root.iter(W + 'p'):
        runs = []
        for r in p.iter(W + 'r'):
            sup = r.find('.//w:vertAlign', NS)
            is_sup = sup is not None and sup.get(W + 'val') == 'superscript'
            pieces = []
            for ch in r:
                tag = ch.tag.rsplit('}', 1)[-1]
                if tag == 't':
                    pieces.append(ch.text or '')
                elif tag == 'sym':
                    try:
                        _ch = chr(int(ch.get(W + 'char', '20AC'), 16))
                        pieces.append('–' if _ch == '\uf02d' else _ch)
                    except Exception: pass
                elif tag in ('tab', 'br'):
                    pieces.append(' ')
            txt = ''.join(pieces)
            if txt:
                runs.append((txt, is_sup))
        if runs:
            paras.append(runs)
    return paras

def plain(runs):
    return ''.join(t for t, _ in runs).strip()

def display(runs):
    """Superscript runs rendered as -sub (digits/parens normalised to digits)."""
    out = []
    for txt, is_sup in runs:
        if is_sup:
            digits = re.sub(r'\D', '', txt)
            out.append(f'-{digits}' if digits else txt)
        else:
            out.append(txt)
    return ''.join(out).strip()

SUP_LIT = {'⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9'}
def _expand_sup_literal(runs):
    """Literal Unicode superscript digits (e.g. '26¹') -> separate sup runs,
    so superscript-numbered articles parse like vertAlign runs (26-1)."""
    out = []
    for txt_r, is_sup in runs:
        if is_sup or not any(c in SUP_LIT for c in txt_r):
            out.append((txt_r, is_sup))
            continue
        buf = ''
        i = 0
        while i < len(txt_r):
            c = txt_r[i]
            if c in SUP_LIT:
                if buf:
                    out.append((buf, False))
                    buf = ''
                digs = ''
                while i < len(txt_r) and txt_r[i] in SUP_LIT:
                    digs += SUP_LIT[txt_r[i]]
                    i += 1
                out.append((digs, True))
                continue
            buf += c
            i += 1
        if buf:
            out.append((buf, False))
    return out

def heading_key(runs):
    """Run-aware article-heading parse. Returns normalised key or None."""
    runs = _expand_sup_literal(runs)
    # must contain 'straipsnis' in first ~4 runs / first 40 chars of plain text
    txt = plain(runs)
    if 'straipsnis' not in txt[:60]:
        return None
    base_parts, sub_parts, seen_word = [], [], False
    for txt_r, is_sup in runs:
        if 'straipsnis' in txt_r:
            # text before 'straipsnis' in this run may hold trailing digits
            pre = txt_r.split('straipsnis')[0]
            if is_sup:
                sub_parts.append(pre)
            else:
                base_parts.append(pre)
            seen_word = True
            break
        (sub_parts if is_sup else base_parts).append(txt_r)
    base = re.sub(r'\s+', '', ''.join(base_parts)).strip(' .')
    sub_raw = ''.join(sub_parts)
    sub = re.sub(r'\D', '', sub_raw)
    m = re.fullmatch(r'\d+(?:\.\d+)?', base or '')
    if not m:
        return None
    # sanity: plain text must start with base followed by sup/sub/space then straipsnis
    if not re.match(rf'^{re.escape(base)}(?:\s*\(\d+\)|\s+\d+|-\d+)?\s*straipsnis\b', txt.replace('\xa0', ' ')):
        # allow display-form check instead
        d = display(runs)
        if not re.match(rf'^{re.escape(base)}(?:-\d+)?\s*straipsnis\b', d):
            return None
    return f'{base}-{sub}' if sub else base

def is_part_start(txt):
    m = re.match(r'^\*?(\d+)(?:\s*\((\d+)\)|\s+(\d+))?\s*\.\s', txt) or re.match(r'^\*?(\d+)\s+\.\s', txt) or re.match(r'^\*?(\d+)\.\s', txt)
    if m:
        sub = m.group(2) or m.group(3)
        return f'{m.group(1)}-{sub}' if sub else m.group(1)
    return None

def parse_act(name):
    paras = read_paras(name)
    texts = [plain(r) for r in paras]
    full_lower = '\n'.join(texts).lower()
    guards = {}
    guards['zip_and_paras_ok'] = len(paras) > 100
    suv = None
    for t in texts[:8]:
        m = re.search(r'Suvestinė redakcija nuo [^\n]{0,50}', t)
        if m: suv = m.group(0); break
    guards['suvestine_marker'] = suv is not None
    hits = [c for c in COMMENTARY if c in full_lower]
    guards['no_commentary_phrases'] = (len(hits) == 0)
    guards['commentary_hits'] = hits

    # approval-law split
    code_start = 0; split_how = 'none (standalone act)'
    for i, t in enumerate(texts):
        if re.match(r'(?i)^PATVIRTINT(AS|A)\b', t) and 'įstatymu' in ' '.join(texts[i:i+4]):
            code_start = i; split_how = 'PATVIRTINT marker'; break
    # annex truncation: standalone PRIEDAS heading after at least 10 headings seen later; take first standalone priedas para in code part
    annex_at = len(paras)
    for i in range(code_start, len(paras)):
        if re.fullmatch(r'(?i)\d*\s*PRIEDAS', texts[i].strip()):
            annex_at = i; break
        # appended amendment-history bibliography (TAR HTML/DOCX tail): bare "Pakeitimai:" heading
        # (items split across paras in DOCX), or "1. Lietuvos Respublikos Seimas, Įstatymas Nr. ..." (HTML form)
        if i > code_start + 50 and re.fullmatch(r'(?i)pakeitimai\s*:', texts[i].strip()):
            annex_at = i; break
        if re.match(r'^\d+\.\s+Lietuvos Respublikos Seimas, Įstatymas Nr\.', texts[i]):
            annex_at = i; break
    # first pass headings in code part (before annex)
    heads = []  # (para_idx, key)
    for i in range(code_start, annex_at):
        k = heading_key(paras[i])
        if k: heads.append((i, k))
    guards['headings_found'] = len(heads) >= 10
    # historical redactions: para matching "<art> straipsnio redakcija nuo" -> next heading segment is historical
    historical_para_starts = set()
    hist_heading_idx = set()
    for i in range(code_start, annex_at):
        if re.match(r'^\d+(?:\.\d+)?(?:\s*\(\d+\)|\s+\d+)?\s*straipsnio redakcija nuo', texts[i]):
            # next heading after i is historical
            for j, (hi, k) in enumerate(heads):
                if hi > i:
                    hist_heading_idx.add(j); historical_para_starts.add(i); break
    hist_heads = {heads[j] for j in hist_heading_idx}
    # build articles
    articles = []
    for j, (hi, k) in enumerate(heads):
        if j in hist_heading_idx: continue
        nxt = heads[j+1][0] if j+1 < len(heads) else annex_at
        # segment paras (include historical intro lines? they sit between articles; segment of previous article may swallow them - handled in normative strip)
        seg_paras_idx = list(range(hi, nxt))
        # normative text: strip footnote blocks
        norm_texts = []
        norm_disp = []
        in_foot = False
        parts = []
        repealed = False
        for pi in seg_paras_idx[1:]:
            t = texts[pi]
            low = t.lower()
            if low.startswith(FOOTNOTE_STARTERS) or re.match(r'(?i)^straipsnio\s+(?:dalies\s+|punkto\s+)?pakeitimai\s*:', t):
                in_foot = True; continue
            if in_foot:
                if is_part_start(t) or re.match(r'^\d+\)\s', t) or re.match(r'^(?:I|V|X|\d)+\s+SKYRIUS', t, re.I):
                    in_foot = False
                else:
                    continue
            if re.match(r'(?i)^neteko galios', t):
                repealed = True
            norm_texts.append(t)
            norm_disp.append(display(paras[pi]))
            pk = is_part_start(t)
            if pk: parts.append(pk)
        # placeholder repealed: heading para itself followed by Neteko galios text in same/next para
        if re.search(r'Neteko galios', texts[hi]) or (seg_paras_idx[1:] and re.match(r'(?i)^neteko galios', texts[seg_paras_idx[1]])):
            repealed = True
        _nt = ' '.join(norm_disp)
        _nt = re.sub(r'(\d)\.\s+(\d)', r'\1.\2', _nt)
        _nt = re.sub(r'(\d)\s+\.(\d)', r'\1.\2', _nt)
        _nt = re.sub(r'\s+', ' ', _nt)
        articles.append({'para': hi, 'key': k, 'repealed_placeholder': repealed,
                         'parts_para_starts': parts,
                         'norm_text': _nt,
                         'footnote_stripped_text': ' '.join(norm_texts)})
    keys = [a['key'] for a in articles]
    dups = [k for k, c in Counter(keys).items() if c > 1]
    guards['no_duplicate_keys'] = len(dups) == 0
    guards['duplicate_keys'] = dups
    guards['suvestine'] = suv
    guards['split'] = split_how
    guards['annex_para'] = annex_at if annex_at < len(paras) else None
    guards['historical_redactions_excluded'] = len(hist_heads)
    guards['paras_total'] = len(paras)
    guards['code_start_para'] = code_start
    ok = all(guards[g] for g in ['zip_and_paras_ok', 'suvestine_marker', 'no_commentary_phrases', 'headings_found', 'no_duplicate_keys'])
    return {'act': name, 'tar_id': TAR_ID[name], 'guards': guards, 'pass': ok, 'articles': articles, 'texts': texts}

def display_join(paras, idxs, texts):
    parts = []
    for i in idxs:
        parts.append(display(paras[i]))
    s = ' '.join(parts)
    s = re.sub(r'(\d)\.\s+(\d)', r'\1.\2', s)
    s = re.sub(r'(\d)\s+\.(\d)', r'\1.\2', s)
    s = re.sub(r'\s+', ' ', s)
    return s

# ---- target classification (sentence-aware, list carry-over) ----
TARGET_PHRASES = []
def add(t, ps):
    for p in ps: TARGET_PHRASES.append((t, p))
add('SELF', ['šio kodekso', 'šio įstatymo', 'šiame kodekse', 'šiame įstatyme'])
add('CK', ['civilinio kodekso', 'civiliniame kodekse', 'civilinis kodeksas', 'civilinio proceso kodekso'])  # CPK added after BK to win longer? handled by longest-end
add('BPK', ['baudžiamojo proceso kodekso', 'baudžiamajame proceso kodekse', 'baudžiamojo proceso kodeksas'])
add('BK', ['baudžiamojo kodekso', 'baudžiamajame kodekse', 'baudžiamasis kodeksas'])
add('CPK', ['civilinio proceso kodekso', 'civiliniame proceso kodekse', 'civilinio proceso kodeksas'])
add('DK', ['darbo kodekso', 'darbo kodekse', 'darbo kodeksas'])
add('ANK', ['administracinių nusižengimų kodekso', 'administracinių nusižengimų kodeksas'])
add('ABTI', ['administracinių bylų teisenos įstatymo', 'administracinių bylų teisenos įstatyme', 'administracinės teisenos įstatymo'])
add('KEL', ['kelių transporto kodekso', 'kelių transporto kodeksas'])
add('VVT', ['vidaus vandenų transporto kodekso', 'vidaus vandenų transporto kodeksas'])
add('KONST', ['konstitucijos'])
ABBR = {'CK': 'CK', 'BK': 'BK', 'BPK': 'BPK', 'CPK': 'CPK', 'DK': 'DK', 'ANK': 'ANK', 'ABTĮ': 'ABTI'}
# remove accidental CK->CP phrase duplicate (keep CPK entries; CK list had civilinio proceso kodekso by mistake in add above - drop that one CK entry)
TARGET_PHRASES = [(t, p) for (t, p) in TARGET_PHRASES if not (t == 'CK' and p == 'civilinio proceso kodekso')]

ABBREV = {'nr', 'str', 'd', 'm', 'vs', 'kt', 'pav', 'el', 'p', 't', 'ln', 'į'}
def sentence_start(s, pos):
    # boundary: '. ' preceded by a letter (not digit/list-number) and word before dot not an abbreviation
    best = 0
    for m in re.finditer(r'(?<=[A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž])\.\s+', s[:pos]):
        w = re.search(r'([A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž]+)$', s[:m.start()])
        if w and w.group(1).lower() in ABBREV:
            continue
        best = m.end()
    return best

EU_PHRASES = ['reglamento', 'reglamentas', 'direktyvos', 'direktyva', 'pagrindų sprendimo',
              'sutarties dėl europos sąjungos veikimo', 'sutartis dėl europos sąjungos veikimo',
              'europos sąjungos sutarties', 'europos sąjungos veikimo sutarties']
# generic named-act indicator: "<X> įstatymo/kodekso" followed by quote / Nr. / article number /
# capitalised title word. Excludes "šio įstatymo" (SELF handled by TARGET_PHRASES).
GENERIC_LAW_RE = re.compile(r'(?<!šio )(?<!šiame )(?<![A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž])(?:[A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž][A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž\-]*[\s,]+){1,3}?(?:įstatym\w*|kodeks\w*)(?:\s+(?:„[^“]{2,}“|"[^"]{2,}"|nr\.?\s*[A-Z0-9]|\d[\d.\-]*(?:\s*,\s*\d[\d.\-]*)*(?:\s+ir\s+\d[\d.\-]*)?\s+straipsni|[IVX]{1,5}\s+skyriaus\b[^0-9]{0,60}?\d[\d.\-]*(?:\s*,\s*\d[\d.\-]*)*\s+straipsni))')
BARE_KODEKSO_RE = re.compile(r'(?<![A-Za-zĄČĘĖĮŠŲŪŽ])Kodekso(?![A-Za-zĄČĘĖĮŠŲŪŽ])')
BARE_ISTATYMO_RE = re.compile(r'(?<![A-Za-zĄČĘĖĮŠŲŪŽ])Įstatym\w*')
SAMPLE_CODES = {'CK', 'BK', 'BPK', 'CPK', 'DK', 'ANK', 'KEL', 'VVT'}

def classify_at_v1(s, pos, selfkey):
    ss = sentence_start(s, pos)
    seg = s[ss:pos]; low = seg.lower()
    best = None; best_end = -1
    for target, phrase in TARGET_PHRASES:
        p = low.rfind(phrase)
        if p >= 0 and p + len(phrase) > best_end: best_end = p + len(phrase); best = target
    for abbr, target in ABBR.items():
        for m in re.finditer(rf'(?<![A-Za-zĄČĘĖĮŠŲŪŽ]){abbr}(?![A-Za-zĄČĘĖĖĮŠŲŪŽ])', seg):
            if m.end() > best_end: best_end = m.end(); best = target
    eu_pos = max([low.rfind(x) for x in ['reglamento', 'reglamentas', 'direktyvos', 'direktyva', 'pagrindų sprendimo']] + [-1])
    if eu_pos >= 0 and eu_pos + 8 > best_end: return 'EU'
    ol_end = -1
    for mm in re.finditer(r'įstatym\w*\s+(?:„[^“]{3,}“|"[^"]{3,}"|nr\.?)', low):
        ol_end = max(ol_end, mm.end())
    if ol_end > best_end:
        return 'OTHERLAW'
    if best is None and re.search(r'(?:įstatymo|įstatymu)\s*$', seg.lower()[-40:]):
        return 'OTHERLAW'
    if best is None and re.search(r'(?<![a-ząčęėįšųūž])kodekso\s*$', seg.lower()[-40:]):
        return 'OTHERLAW'
    if best is None:
        win = s[max(ss, pos - 700):pos].lower()
        b2 = None; be2 = -1
        for target, phrase in TARGET_PHRASES:
            if target == 'SELF': continue
            p = win.rfind(phrase)
            if p >= 0 and p + len(phrase) > be2: be2 = p + len(phrase); b2 = target
        if b2: return b2
        return selfkey
    return selfkey if best == 'SELF' else best

def classify_at(s, pos, selfkey, ctx=None):
    """v2: proximity-scored indicators (end position, then priority).

    ctx may carry: self_is_code (bool; default: selfkey in SAMPLE_CODES),
    amending_target (truthy label: bare refs in an amending law cite the
    target act -> returns 'TARGET'; quoted replacement text likewise).
    Returns selfkey / sample code / 'OTHERLAW' / 'EU' / 'KONST' / 'TARGET'.
    """
    ctx = ctx or {}
    self_is_code = ctx.get('self_is_code', selfkey in SAMPLE_CODES)
    amending = bool(ctx.get('amending_target'))
    ss = sentence_start(s, pos)
    # segment boundaries: numbered points ("3. Pakeisti ...") and closing-quote ends
    # (".“ ") start a fresh instruction; indicators before them belong to the prior point.
    _b = ss
    for m in re.finditer(r'(?<![\d.])\d+\.\s+(?=[A-ZĄČĘĖĮŠŲŪŽ])', s[_b:pos]):
        ss = _b + m.end()
    _b = ss
    for m in re.finditer(r'[“”]\.\s+', s[_b:pos]):
        ss = _b + m.end()
    seg = s[ss:pos]; low = seg.lower()
    # candidates: (end, priority, target) -- higher priority wins ties at same end
    cands = []
    for target, phrase in TARGET_PHRASES:
        p = low.rfind(phrase)
        if p >= 0: cands.append((p + len(phrase), 3, target))
    for abbr, target in ABBR.items():
        for m in re.finditer(rf'(?<![A-Za-zĄČĘĖĮŠŲŪŽ]){abbr}(?![A-Za-zĄČĘĖĖĮŠŲŪŽ])', seg):
            cands.append((m.end(), 3, target))
    eu_end = -1
    for x in EU_PHRASES:
        p = low.rfind(x)
        if p >= 0: eu_end = max(eu_end, p + len(x))
    if eu_end >= 0: cands.append((eu_end, 3, 'EU'))
    # generic named act (any "X įstatymo ..."), low priority: sample/SELF phrases win ties.
    # Match on text extended past pos: the required following context ("6 straipsnio")
    # is the reference itself, so it is not inside seg. Head must end at/before pos.
    seg_ext = s[ss:pos + 80]
    gen_end = -1
    for mm in GENERIC_LAW_RE.finditer(seg_ext):
        mhead = re.search(r'(?:įstatym\w*|kodeks\w*)', mm.group(0))
        if mhead and mm.start() + mhead.end() <= len(seg):
            gen_end = max(gen_end, mm.start() + mhead.end())
    if gen_end >= 0: cands.append((gen_end, 1, 'OTHERLAW'))
    # bare capitalised "Kodekso" = own code when citing act is a code (G1)
    bk = None
    for mm in BARE_KODEKSO_RE.finditer(seg):
        bk = mm.end()
    if bk is not None:
        cands.append((bk, 2, 'SELF' if self_is_code else 'OTHERLAW'))
    # bare capitalised "Įstatymo" = generic this-law reference (never a named other law);
    # in amending quoted text the quote rule below remaps SELF -> TARGET
    bi = None
    for mm in BARE_ISTATYMO_RE.finditer(seg):
        bi = mm.end()
    if bi is not None:
        cands.append((bi, 2, 'SELF'))
    best = None; best_key = (-1, -1)
    for end, pri, t in cands:
        if (end, pri) > best_key: best_key = (end, pri); best = t
    best_end = best_key[0]
    # quoted amendment text in an amending law: "šio įstatymo" inside „...“ denotes the TARGET.
    # Track quote depth from the start of the article text (s is per-article norm_text);
    # the opener may be thousands of chars before the reference.
    stack = []
    for i, ch in enumerate(s[:pos]):
        if ch == '„': stack.append(i)
        elif ch == '“' and stack: stack.pop()
    in_quote = len(stack) > 0
    if amending and in_quote and (best is None or best == 'SELF'):
        if best is None or ss + best_end > stack[-1]: return 'TARGET'
    if best is None:
        if amending: return 'TARGET'
        if re.search(r'(?:įstatym\w*|kodeks\w*)\s*$', seg.lower()[-40:]):
            return 'OTHERLAW'
        # fallback: named sample/generic indicator within 700 chars (long enumerations),
        # unless a SELF phrase intervenes between indicator and reference
        win_start = max(ss, pos - 700)
        win = s[win_start:pos].lower()
        b2 = None; be2 = -1; b2pri = -1
        for target, phrase in TARGET_PHRASES:
            if target == 'SELF': continue
            p = win.rfind(phrase)
            if p >= 0 and (p + len(phrase), 3) > (be2, b2pri): be2 = p + len(phrase); b2pri = 3; b2 = target
        gen2 = -1
        win_ext = s[win_start:pos + 80]
        for mm in GENERIC_LAW_RE.finditer(win_ext):
            mhead = re.search(r'(?:įstatym\w*|kodeks\w*)', mm.group(0))
            if mhead and mm.start() + mhead.end() <= len(win):
                gen2 = max(gen2, mm.start() + mhead.end())
        if gen2 > be2: b2 = 'OTHERLAW'; be2 = gen2
        for x in EU_PHRASES:
            p = win.rfind(x)
            if p >= 0 and p + len(x) > be2: be2 = p + len(x); b2 = 'EU'
        if b2:
            tail = win[be2:]
            if not re.search(r'šio\s+(?:įstatymo|kodekso)|šiame\s+(?:įstatyme|kodekse)', tail):
                return b2
        return selfkey
    return selfkey if best == 'SELF' else best

REF_RE = re.compile(r'(?<![\d.])(\d+(?:\.\d+)?)(?:-(\d{1,2}))?\s+straipsni(?:o|ai|ų|yje|is|į|uose)\b')
RANGE_RE = re.compile(r'(?<![\d.])(\d+(?:\.\d+)?)(?:-(\d{1,2}))?\s*[–—]\s*(\d+(?:\.\d+)?)(?:-(\d{1,2}))?\s+straipsni')
PART_RE = re.compile(r'\s+(\d+)(?:-(\d+))?\s+(?:dalies|dalyje|dalis|dalį)\b')

def norm_ref_text(s):
    # strip footnote blocks at paragraph level already done via footnote_stripped_text per article;
    # here work on joined normative text: remove footnote starter sentences crudely
    s = re.sub(r'\(?(?:Straipsnio(?: dalies| punkto)? pakeitimai|Papildyta straipsniu|Kodeksas papildytas straipsniu|Įstatymas papildytas straipsniu)[^)]{0,220}', ' ', s)
    return s

def main():
    acts = {}
    report = {}
    for name in ACTS:
        res = parse_act(name)
        acts[name] = res
        ag = res['guards']
        print(f"{name}: pass={res['pass']} articles={len(res['articles'])} dups={ag['duplicate_keys']} hist_excluded={ag['historical_redactions_excluded']} split={ag['split']} suv={ag['suvestine']}")
        if ag['commentary_hits']: print('  COMMENTARY HITS:', ag['commentary_hits'])
    # article sets
    artsets = {name: {a['key']: a for a in acts[name]['articles']} for name in ACTS}
    print('\n=== reference validation on footnote-stripped normative text ===')
    all_broken = []
    per_act = {}
    for name in ACTS:
        kinds = Counter(); broken = []; partbad = []; total = 0; withpart = 0
        for a in acts[name]['articles']:
            s = a['norm_text']  # footnote-stripped display text built during parsing
            # ranges first (record endpoints, then mask to avoid double single count)
            spans = []
            for m in RANGE_RE.finditer(s):
                total += 1
                k1 = f"{m.group(1)}-{m.group(2)}" if m.group(2) else m.group(1)
                k2 = f"{m.group(3)}-{m.group(4)}" if m.group(4) else m.group(3)
                target = classify_at(s, m.start(), name)
                kinds[target] += 1
                spans.append((m.start(), m.end()))
                if target in artsets:
                    for ep in (k1, k2):
                        if ep not in artsets[target]:
                            broken.append({'from': name, 'to': target, 'ref': ep, 'kind': 'range-endpoint', 'article': a['key'],
                                           'ctx': s[max(0,m.start()-90):m.end()+40]})
            masked = list(s)
            for st, en in spans:
                for i in range(st, en): masked[i] = ' '
            s2 = ''.join(masked)
            for m in REF_RE.finditer(s2):
                total += 1
                key = f"{m.group(1)}-{m.group(2)}" if m.group(2) else m.group(1)
                target = classify_at(s, m.start(), name)
                kinds[target] += 1
                pm = PART_RE.match(s, m.end())
                part = None
                if pm: part = f"{pm.group(1)}-{pm.group(2)}" if pm.group(2) else pm.group(1)
                if part: withpart += 1
                if target in artsets:
                    if key not in artsets[target]:
                        broken.append({'from': name, 'to': target, 'ref': key, 'part': part, 'kind': 'single', 'article': a['key'],
                                       'ctx': s[max(0,m.start()-100):m.end()+50]})
                    elif part:
                        tgt = artsets[target][key]
                        # parts from para-starts; fallback: max sequential part marker in norm text
                        ps = set(tgt['parts_para_starts'])
                        if part not in ps:
                            # inline fallback scan
                            seq = set()
                            exp = 1
                            for mm in re.finditer(r'(?<![\d.])(\d{1,2})\s*\.\s+[A-ZĄČĘĖĮŠŲŪŽ]', tgt['norm_text']):
                                if int(mm.group(1)) == exp: seq.add(str(exp)); exp += 1
                            if part in seq or (tgt['parts_para_starts'] and part.split('-')[0] in [p.split('-')[0] for p in tgt['parts_para_starts']]):
                                pass
                            elif ps or seq:
                                partbad.append({'from': name, 'to': target, 'ref': key, 'part': part, 'article': a['key'],
                                                'detected_para_parts': sorted(ps)[:12],
                                                'ctx': s[max(0,m.start()-80):m.end()+40]})
        per_act[name] = {'refs_total_extracted': total, 'by_target': dict(kinds), 'with_part': withpart, 'broken': broken, 'part_bad': partbad}
        print(f"{name}: refs={total} with_part={withpart} broken={len(broken)} part_bad={len(partbad)} by_target={dict(kinds)}")
        for b in broken: print('  BROKEN', b['kind'], b['from'], 'art', b['article'], '->', b['to'], b['ref'], 'part', b.get('part'), '|', re.sub(r'\s+', ' ', b['ctx'])[:210])
        for b in partbad: print('  PARTBAD', b['from'], 'art', b['article'], '->', b['to'], b['ref'], 'part', b['part'], 'detected', b['detected_para_parts'], '|', re.sub(r'\s+', ' ', b['ctx'])[:190])
        all_broken += broken
    # gaps (informational)
    print('\n=== numbering gaps (base numbers, informational) ===')
    for name in ACTS:
        keys = [a['key'] for a in acts[name]['articles']]
        if name == 'CK':
            bybook = defaultdict(set)
            for k in keys:
                mm = re.match(r'(\d+)\.(\d+)', k)
                if mm: bybook[mm.group(1)].add(int(mm.group(2)))
            gaps = {b: [i for i in range(1, max(s)+1) if i not in s] for b, s in sorted(bybook.items())}
            gaps = {b: g for b, g in gaps.items() if g}
            print('CK gaps:', gaps)
        else:
            bases = sorted({int(re.match(r'\d+', k).group(0)) for k in keys})
            miss = [i for i in range(1, max(bases)+1) if i not in set(bases)] if bases else []
            print(name, 'max base:', max(bases) if bases else None, 'missing bases:', miss)
    # write outputs
    outdir = os.path.join(BASE, 'extracted_v1'); os.makedirs(outdir, exist_ok=True)
    for name in ACTS:
        data = {'act': name, 'tar_id': TAR_ID[name], 'guards': acts[name]['guards'], 'pass': acts[name]['pass'],
                'articles': [{kk: vv for kk, vv in a.items() if kk not in ('norm_text', 'footnote_stripped_text')} | {'norm_text': a['norm_text']} for a in acts[name]['articles']],
                'validation': per_act[name]}
        json.dump(data, open(os.path.join(outdir, name + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(per_act, open(os.path.join(outdir, 'validation.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print('\nTOTAL broken candidates (pre-adjudication):', len(all_broken))
    print('wrote', outdir)

if __name__ == '__main__':
    main()
