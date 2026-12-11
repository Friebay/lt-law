import json, re, os, zipfile, urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# data-root fallback: original sample dir (parent of repo) holds pilot/, tar_index, extracted_v1
def _find(rel):
    for cand in [os.path.join(BASE, rel), os.path.join(os.path.dirname(BASE), rel)]:
        if os.path.exists(cand): return cand
    return os.path.join(BASE, rel)
PILOT = os.path.dirname(_find(os.path.join('pilot', 'rand_IX-1565.docx')))
DATA = os.path.dirname(PILOT)
_epath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extractor.py')
src = open(_epath, encoding='utf-8').read().split("if __name__ == '__main__':")[0]
ns = {'__file__': _epath}; exec(src, ns)
classify_at = ns['classify_at']; heading_key = ns['heading_key']; display = ns['display']; plain = ns['plain']
FOOT = ns['FOOTNOTE_STARTERS']
W = ns['W']; NS = ns['NS']

# --- fetch Rinkimų kodeksas (XIV-1381) which the rusis filter missed ---
def fetch_rinkimai():
    did = '418f26f0082b11edb4cae1b158f98ea5'
    dst = os.path.join(PILOT, 'code_XIV-1381.docx')
    if os.path.exists(dst) and os.path.getsize(dst) > 5000: return
    def get(u):
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
        return urllib.request.urlopen(req, timeout=180).read()
    try:
        page = get(f'https://www.e-tar.lt/portal/lt/legalAct/{did}/asr').decode('utf-8', 'replace')
        eds = sorted(set(re.findall(r'actualedition/[^/]+/([A-Za-z0-9_-]+)/', page)))
        if not eds: raise RuntimeError('no edition')
        data = get(f'https://e-tar.lt/rs/actualedition/{did}/{eds[0]}/format/MSO2010_DOCX/')
        print('Rinkimai via actualedition', eds[0])
    except Exception as e:
        print('Rinkimai asr fail, legalact fallback:', e)
        data = get(f'https://e-tar.lt/rs/legalact/{did}/format/MSO2010_DOCX/')
    open(dst, 'wb').write(data)
    print('Rinkimai bytes', len(data))
# v2: no fetching side effect (file already in pilot/); kept function for reference.

def read_paras_path(path):
    z = zipfile.ZipFile(path)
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
                if tag == 't': pieces.append(ch.text or '')
                elif tag == 'sym':
                    try:
                        c = chr(int(ch.get(W + 'char', '20AC'), 16))
                        pieces.append('–' if c == '\uf02d' else c)
                    except Exception: pass
                elif tag in ('tab', 'br'): pieces.append(' ')
            txt = ''.join(pieces)
            if txt: runs.append((txt, is_sup))
        if runs: paras.append(runs)
    return paras

def parse_pilot(path):
    paras = read_paras_path(path)
    texts = [plain(r) for r in paras]
    suv = None
    for t in texts[:8]:
        m = re.search(r'Suvestinė redakcija nuo (\d{4}-\d{2}-\d{2})', t)
        if m: suv = m.group(1); break
    code_start = 0
    for i, t in enumerate(texts):
        if re.match(r'(?i)^PATVIRTINT(AS|A)\b', t) and 'įstatymu' in ' '.join(texts[i:i+4]):
            code_start = i; break
    annex_at = len(paras)
    for i in range(code_start, len(paras)):
        if re.fullmatch(r'(?i)\d*\s*PRIEDAS', texts[i].strip()) or (i > code_start + 50 and re.fullmatch(r'(?i)pakeitimai\s*:', texts[i].strip())) or re.match(r'^\d+\.\s+Lietuvos Respublikos Seimas, Įstatymas Nr\.', texts[i]):
            annex_at = i; break
    heads = []
    for i in range(code_start, annex_at):
        k = heading_key(paras[i])
        if k: heads.append((i, k))
    hist = set()
    for j, (hi, k) in enumerate(heads):
        for i in range(code_start, annex_at):
            pass
    # historical redactions: heading right after a redakcija-intro para
    hist_idx = set()
    for j, (hi, k) in enumerate(heads):
        if j and re.match(r'^\d+(?:\.\d+)?(?:\s*\(\d+\)|\s+\d+)?\s*straipsnio redakcija nuo', texts[hi-1] if hi else ''):
            hist_idx.add(j)
    articles = []
    for j, (hi, k) in enumerate(heads):
        if j in hist_idx: continue
        nxt = heads[j+1][0] if j + 1 < len(heads) else annex_at
        repeal_date = 0
        m = re.search(r'Neteko galios nuo (\d{4})-(\d{2})-(\d{2})', display(paras[hi]))
        placeholder = bool(m) or (hi + 1 < nxt and bool(re.match(r'(?i)^\s*neteko galios', texts[hi+1])))
        if m: repeal_date = int(m.group(1)) * 10000 + int(m.group(2)) * 100 + int(m.group(3))
        parts = {}; cur = None; norm = []
        in_foot = False
        for pi in range(hi + 1, nxt):
            t = texts[pi]
            if re.match(r'^\d+(?:\.\d+)?(?:\s*\(\d+\)|\s+\d+)?\s*straipsnio redakcija nuo', t): break
            d = display(paras[pi])
            if t.lower().startswith(FOOT) or re.match(r'(?i)^straipsnio\s+(?:dalies\s+|punkto\s+)?pakeitimai\s*:', t):
                in_foot = True; continue
            pm = re.match(r'^(\d+(?:-\d+)?)\s*\.\s', d)
            if in_foot and not pm and not re.match(r'^\d+\)\s', d):
                continue
            in_foot = False
            norm.append(d)
            if pm:
                cur = pm.group(1)
                ent = parts.setdefault(cur, {'points': set(), 'repeal_date': 0})
                rm = re.search(r'Neteko galios nuo (\d{4})-(\d{2})-(\d{2})', d[:60])
                if rm: ent['repeal_date'] = int(rm.group(1)) * 10000 + int(rm.group(2)) * 100 + int(rm.group(3))
                continue
            qm = re.match(r'^(\d+)\)\s', d)
            if qm and cur is not None: parts[cur]['points'].add(int(qm.group(1)))
        nt = re.sub(r'\s+', ' ', ' '.join(norm))
        nt = re.sub(r'(\d)\.\s+(\d)', r'\1.\2', nt); nt = re.sub(r'(\d)\s+\.(\d)', r'\1.\2', nt)
        articles.append({'key': k, 'placeholder': placeholder, 'repeal_date': repeal_date,
                         'parts': {kk: {'points': sorted(v['points']), 'repeal_date': v['repeal_date']} for kk, v in parts.items()},
                         'norm_text': nt})
    return {'suvestine_from': suv, 'articles': articles, 'paras': len(paras)}

sel = json.load(open(_find('pilot_selection.json') if os.path.exists(_find('pilot_selection.json')) else os.path.join(BASE, 'data', 'pilot_selection.json'), encoding='utf-8'))
meta = {}
for tag, key in [('code', 'codes'), ('rand', 'random100')]:
    for r in sel[key]:
        dok = re.sub(r'[^A-Za-z0-9-]+', '_', (r.get('atv_dok_nr') or r.get('dokumento_id')))
        meta[f'{tag}_{dok}'] = r
meta['code_XIV-1381'] = {'dokumento_id': '418f26f0082b11edb4cae1b158f98ea5', 'atv_dok_nr': 'XIV-1381',
                         'pavadinimas': 'Lietuvos Respublikos rinkimų kodekso patvirtinimo, įsigaliojimo ir įgyvendinimo konstitucinis įstatymas'}

# sample9 sets
sample9 = {}
for a in ns['ACTS']:
    d = json.load(open(_find(os.path.join('extracted_v1', a + '.json')), encoding='utf-8'))
    sample9[a] = {x['key']: x for x in d['articles']}

# TAR index for otherlaw resolution (reuse resolver TarIndex/identifiers)
rsrc = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resolver.py'), encoding='utf-8').read().rsplit("\nif __name__", 1)[0]
rns = {'__file__': os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resolver.py')}; exec(rsrc, rns)
idx = rns['TarIndex'](_find('tar_index.jsonl'))
identifiers = rns['identifiers']; parse_date = rns['parse_date']

# ---------- amending-law target extraction (v2) ----------
def is_amending_title(t):
    low = (t or '').lower().strip()
    if low.startswith('dėl ') and 'įgyvendinimo' in low: return False
    return bool(low.endswith('įstatymas') and ('pakeitimo' in low or 'papildymo' in low
                or 'pripažinimo netekusiu galios' in low))

def target_phrase_from_title(t):
    s = (t or '').strip()
    s = re.split(r'\s+Nr\.\s*', s)[0]
    s = re.split(r'\s+\d+(?:-\d+)?(?:\s*,\s*\d+(?:-\d+)?)+\s+', s)[0]
    s = re.split(r'\s+\d+(?:-\d+)?\s+straipsni', s)[0]
    s = re.sub(r'\s*(pakeitimo|papildymo)\s+įstatymas\s*$', '', s, flags=re.I)
    s = re.sub(r'\s*pripažinimo netekusiu galios\s+įstatymas\s*$', '', s, flags=re.I)
    pats = [r'\s+\d+(?:\.\d+)?(?:-\d+)?\s+straipsni\w*$', r'\s+straipsnių\s*$', r'\s+straipsnio\s*$',
            r'\s+straipsnis\s*$', r'\s+dalies\s*$', r'\s+punkto\s*$', r'\s+ir\s*$', r'\s+\d+\s*$', r',\s*$']
    changed = True
    while changed:
        changed = False
        for p in pats:
            s2 = re.sub(p, '', s, flags=re.I)
            if s2 != s: s = s2; changed = True
    return s.strip()

DOKNR_RE_T = re.compile(r'\b(?:XIV|XV|IX|XI|XII|XIII|VIII|VII|VI|III|IV|II|I)-\d{1,4}\b')
def _amending_target_once(mrow, parsed, ref_date):
    """Resolve target act of an amending law: Nr. in title first, phrase, DOCX fallback."""
    title = mrow.get('pavadinimas') or ''
    phrase = target_phrase_from_title(title)
    # titles may cite several acts' numbers; prefer non-amending base act with best phrase overlap
    nrs = re.findall(r'\bNr\.\s*([A-ZIVX\d\-]+)', title)
    best = None; best_key = None
    for nr in dict.fromkeys(nrs):
        row, how = idx.lookup(nr, None, None, ref_date=ref_date)
        if not row: continue
        penalty = 1 if is_amending_title(row.get('pavadinimas') or '') else 0
        overlap = len(rns['content_stems'](phrase) & rns['content_stems'](row.get('pavadinimas') or ''))
        key = (penalty, -overlap)
        if best_key is None or key < best_key: best_key = key; best = (row, f'title_nr:{nr}')
    if best: return best
    row, how = idx.lookup(None, None, phrase, ref_date=ref_date)
    if row: return row, f'title:{how}:{phrase[:60]}'
    if parsed:
        for a in parsed['articles'][:8]:
            m = re.search(r'(?:Pakeisti|Papildyti)\s+(?:Lietuvos Respublikos\s+)?(.+?)\s+(?:įstatymo|kodekso)\b', a.get('norm_text') or '')
            if m:
                ph = m.group(1).strip() + ' įstatymas'
                row, how = idx.lookup(None, None, ph, ref_date=ref_date)
                if row: return row, f'docx:{how}:{ph[:60]}'
    return None, f'unresolved phrase={phrase[:80]}'

def amending_target_row(mrow, parsed, ref_date):
    """Chase chained amendments: if resolved target is itself amending, resolve its target."""
    row, how = _amending_target_once(mrow, parsed, ref_date)
    seen = set()
    for _ in range(2):
        if not row or not is_amending_title(row.get('pavadinimas') or ''):
            break
        dok = (row.get('atv_dok_nr') or '').strip()
        if dok in seen: break
        seen.add(dok)
        row2, how2 = _amending_target_once({'pavadinimas': row.get('pavadinimas') or ''}, None, ref_date)
        if not row2 or (row2.get('atv_dok_nr') or '').strip() == dok:
            break
        row, how = row2, f'{how}|via_amending:{dok}'
    return row, how

def part_regions(nt):
    marks = []; exp = 1
    for m in re.finditer(r'(?<![\d.])(\d{1,2})\s*\.\s+[A-ZĄČĘĖĮŠŲŪŽ]', nt):
        if int(m.group(1)) == exp: marks.append((exp, m.start())); exp += 1
    reg = {}
    for i, (pn, st) in enumerate(marks):
        reg[str(pn)] = nt[st: marks[i+1][1] if i + 1 < len(marks) else len(nt)]
    return reg
def points_in(region):
    pts = set(); exp = 1
    for m in re.finditer(r'(?<![\d.])(\d{1,2})\)\s', region):
        if int(m.group(1)) == exp: pts.add(str(exp)); exp += 1
    return pts

REF_RE = ns['REF_RE']
RANGE_RE = re.compile(r'(?<![\d.])(\d+(?:\.\d+)?)(?:-(\d{1,2}))?\s*[–—\u2010-\u2015\u2212]\s*(\d+(?:\.\d+)?)(?:-(\d{1,2}))?\s+straipsni')
PART_RE = re.compile(r'\s+(\d+)(?:-(\d+))?\s+(?:dalies|dalyje|dalis|dalį)\b')
POINT_RE = re.compile(r'\s+(\d+)\s*punkto\b')
LIST_RE = re.compile(r'(?<![\d.])((?:\d+(?:\.\d+)?(?:-\d{1,2})?\s*,\s*)+(?:ir\s+)?\d+(?:\.\d+)?(?:-\d{1,2})?)\s+straipsni(?:ų|ai|uose|ius)\b')
PAIR_RE = re.compile(r'(?<![\d.])(\d+(?:\.\d+)?(?:-\d{1,2})?)\s+ir\s+(\d+(?:\.\d+)?(?:-\d{1,2})?)\s+straipsni(?:ų|ai|uose)\b')

def check_provision(tgt_arts, key, part, pts, norm_text_by_key=None):
    a = tgt_arts.get(key)
    if a is None: return 'missing'
    if a.get('placeholder') or (a.get('repealed_placeholder')): return 'repealed_placeholder'
    if part:
        parts = a.get('parts') or {}
        # pilot articles: parts dict; sample9: parts_para_starts + norm regions
        if parts:
            pk = part
            if pk not in parts:
                if pk.split('-')[0] not in parts: return 'part_missing'
                return 'ok'
            if parts[pk].get('repeal_date'):
                return 'part_repealed'
            if pts:
                have = set(map(str, parts[pk].get('points') or []))
                if have and pts[0] not in have: return 'point_missing'
        else:
            # sample9 shape
            ps = set(a.get('parts_para_starts') or [])
            regs = part_regions(a.get('norm_text') or '')
            base = part.split('-')[0]
            if part not in ps and base not in regs and not ps:
                return 'part_missing'
            if pts:
                region = regs.get(base) or ''
                have = points_in(region) if region else set()
                if have and pts[0] not in have: return 'point_missing'
    return 'ok'

results = []; per_act = {}
files = sorted(f for f in os.listdir(PILOT) if f.endswith('.docx'))
print('pilot files:', len(files))
parsed_cache = {}
for fn in files:
    name = fn[:-5]
    try:
        parsed_cache[name] = parse_pilot(os.path.join(PILOT, fn))
    except Exception as e:
        print('PARSE FAIL', name, e); parsed_cache[name] = None

for fn in files:
    name = fn[:-5]
    P = parsed_cache[name]
    if P is None: continue
    mrow = meta.get(name, {})
    ref_date = parse_date(P['suvestine_from']) if P['suvestine_from'] else parse_date(mrow.get('priimtas'))
    arts = {a['key']: a for a in P['articles']}
    # v2 classifier context: code self-ref + amending-law target
    _title_low = (mrow.get('pavadinimas') or '').lower()
    _is_amend = is_amending_title(mrow.get('pavadinimas') or '')
    _trow = None; _thow = None
    if _is_amend:
        _trow, _thow = amending_target_row(mrow, P, ref_date)
    cctx = {'self_is_code': ('kodeks' in _title_low) or (mrow.get('rusis') == 'Kodeksas') or name.startswith('code_'),
            'amending_target': (_trow.get('atv_dok_nr') if _trow else 'UNRESOLVED') if _is_amend else None}
    kinds = Counter(); flags = []
    for a in P['articles']:
        s = a['norm_text']
        occ = []
        for m in RANGE_RE.finditer(s):
            k1 = f"{m.group(1)}-{m.group(2)}" if m.group(2) else m.group(1)
            k2 = f"{m.group(3)}-{m.group(4)}" if m.group(4) else m.group(3)
            occ.append((m.start(), m.end(), 'range', [k1, k2]))
        spans = [(o[0], o[1]) for o in occ]
        sm = list(s)
        for st, en in spans:
            for i in range(st, en): sm[i] = ' '
        sm = ''.join(sm)
        for m in LIST_RE.finditer(sm):
            mems = []
            for part_ in m.group(1).split(','):
                part_ = re.sub(r'^\s*ir\s+', '', part_).strip()
                mm = re.match(r'(\d+(?:\.\d+)?)(?:-(\d{1,2}))?$', part_)
                if mm: mems.append(f"{mm.group(1)}-{mm.group(2)}" if mm.group(2) else mm.group(1))
            if len(mems) >= 2: occ.append((m.start(), m.end(), 'list', mems))
        lspans = [(o[0], o[1]) for o in occ if o[2] in ('list', 'range')]
        for m in PAIR_RE.finditer(sm):
            if any(st <= m.start() < en for st, en in lspans): continue
            occ.append((m.start(), m.end(), 'pair', [m.group(1), m.group(2)])); lspans.append((m.start(), m.end()))
        for m in REF_RE.finditer(sm):
            if any(st <= m.start() < en for st, en in lspans): continue
            occ.append((m.start(), m.end(), 'single', [f"{m.group(1)}-{m.group(2)}" if m.group(2) else m.group(1)]))
        occ.sort()
        for st, en, kind, keys in occ:
            target = classify_at(s, st, name, cctx)
            pm = PART_RE.match(s, en); part = f"{pm.group(1)}-{pm.group(2)}" if pm and pm.group(2) else (pm.group(1) if pm else None)
            pts = []
            ptm = POINT_RE.match(s, en + (pm.end() - en if pm else 0)) if pm else POINT_RE.match(s, en)
            if ptm: pts = [ptm.group(1)]
            seg = s[ns['sentence_start'](s, st):st]
            ctx = re.sub(r'\s+', ' ', s[max(0, st-100):en+50])
            rec = {'act': name, 'dok_nr': mrow.get('atv_dok_nr'), 'source_suvestine': P['suvestine_from'],
                   'from_article': a['key'], 'kind': kind, 'keys': keys, 'target': target, 'part': part, 'points': pts, 'ctx': ctx}
            if target == name:
                bad = None
                for k in keys:
                    r = check_provision(arts, k, part, pts)
                    if r != 'ok': bad = (k, r); break
                if bad and _is_amend and _trow and bad[1] in ('missing', 'part_missing'):
                    # "šio įstatymo N straipsnio" in an amending law where N is not an
                    # article of the amending act itself denotes the TARGET act
                    # (inserted-text quotations may lack quote marks in some DOCX).
                    rec['target'] = 'TARGET'
                    rec['target_row'] = {'dok_nr': _trow.get('atv_dok_nr'), 'pavadinimas': (_trow.get('pavadinimas') or '')[:90], 'how': _thow}
                    di = parse_date(_trow.get('isigalioja')); dn = parse_date(_trow.get('negalioja'))
                    if ref_date and di and ref_date < di: rec['result'] = 'target_not_yet_in_force'
                    elif ref_date and dn and dn <= ref_date: rec['result'] = 'BROKEN_TARGET_repealed'
                    else: rec['result'] = 'resolved_target_in_force'
                    tdok = (_trow.get('atv_dok_nr') or '').strip()
                    for pname, pp in parsed_cache.items():
                        if pp is None: continue
                        pm_ = meta.get(pname, {})
                        if (pm_.get('atv_dok_nr') or '').strip() == tdok and tdok:
                            tarts = {x['key']: x for x in pp['articles']}
                            bad2 = None
                            for k in keys:
                                r = check_provision(tarts, k, part, pts)
                                if r != 'ok': bad2 = (k, r); break
                            rec['result'] += f'|targetprov_{bad2[1]}:{bad2[0]}' if bad2 else '|targetprov_ok'
                            break
                else:
                    rec['result'] = f'self_{bad[1]}:{bad[0]}' if bad else 'ok_self'
            elif target in sample9:
                bad = None
                for k in keys:
                    r = check_provision(sample9[target], k, part, pts)
                    if r != 'ok': bad = (k, r); break
                rec['result'] = f'sample9_{bad[1]}:{bad[0]}' if bad else 'ok_sample9'
            elif target == 'KONST':
                rec['result'] = 'konst'
            elif target == 'EU':
                rec['result'] = 'eu'
            elif target == 'OTHERLAW':
                dok, quoted, phrase = identifiers(seg)
                row, how = idx.lookup(dok, quoted, phrase, ref_date=ref_date)
                if row is None:
                    rec['result'] = 'unresolved_otherlaw'; rec['identifiers'] = {'dok_nr': dok, 'quoted': quoted, 'phrase': phrase}
                else:
                    rec['target_row'] = {'dok_nr': row.get('atv_dok_nr'), 'pavadinimas': (row.get('pavadinimas') or '')[:90], 'how': how}
                    di = parse_date(row.get('isigalioja')); dn = parse_date(row.get('negalioja'))
                    if ref_date and di and ref_date < di: rec['result'] = 'other_not_yet_in_force'
                    elif ref_date and dn and dn <= ref_date: rec['result'] = 'BROKEN_ACT_repealed'
                    else: rec['result'] = 'resolved_otherlaw_in_force'
                    # provision check if target is a pilot act (match by dok_nr)
                    tdok = (row.get('atv_dok_nr') or '').strip()
                    for pname, pp in parsed_cache.items():
                        if pp is None: continue
                        pm_ = meta.get(pname, {})
                        if (pm_.get('atv_dok_nr') or '').strip() == tdok and tdok:
                            tarts = {x['key']: x for x in pp['articles']}
                            bad = None
                            for k in keys:
                                r = check_provision(tarts, k, part, pts)
                                if r != 'ok': bad = (k, r); break
                            rec['result'] += f'|pilotprov_{bad[1]}:{bad[0]}' if bad else '|pilotprov_ok'
                            break
            elif target == 'TARGET':
                if _trow is None:
                    rec['result'] = 'amending_target_unresolved'
                    rec['target_how'] = _thow
                else:
                    rec['target_row'] = {'dok_nr': _trow.get('atv_dok_nr'), 'pavadinimas': (_trow.get('pavadinimas') or '')[:90], 'how': _thow}
                    di = parse_date(_trow.get('isigalioja')); dn = parse_date(_trow.get('negalioja'))
                    if ref_date and di and ref_date < di: rec['result'] = 'target_not_yet_in_force'
                    elif ref_date and dn and dn <= ref_date: rec['result'] = 'BROKEN_TARGET_repealed'
                    else: rec['result'] = 'resolved_target_in_force'
                    tdok = (_trow.get('atv_dok_nr') or '').strip()
                    for pname, pp in parsed_cache.items():
                        if pp is None: continue
                        pm_ = meta.get(pname, {})
                        if (pm_.get('atv_dok_nr') or '').strip() == tdok and tdok:
                            tarts = {x['key']: x for x in pp['articles']}
                            bad = None
                            for k in keys:
                                r = check_provision(tarts, k, part, pts)
                                if r != 'ok': bad = (k, r); break
                            rec['result'] += f'|targetprov_{bad[1]}:{bad[0]}' if bad else '|targetprov_ok'
                            break
            else:
                rec['result'] = f'classified_{target}'
            results.append(rec)
            _res = rec['result']
            _prov_bad = ('|targetprov_' in _res and not _res.endswith('targetprov_ok')) or ('|pilotprov_' in _res and not _res.endswith('pilotprov_ok'))
            if _prov_bad or not _res.startswith(('ok_', 'resolved_', 'eu', 'konst')):
                flags.append(rec)
    per_act[name] = {'dok_nr': mrow.get('atv_dok_nr'), 'title': (mrow.get('pavadinimas') or '')[:70],
                     'suvestine_from': P['suvestine_from'], 'articles': len(P['articles']),
                     'dup_headings': len(P['articles']) - len({x['key'] for x in P['articles']}), 'flags': len(flags),
                     'is_amending': _is_amend,
                     'amending_target': ({'dok_nr': _trow.get('atv_dok_nr'), 'pavadinimas': (_trow.get('pavadinimas') or '')[:90], 'how': _thow} if _trow else (_thow if _is_amend else None))}
    if flags:
        print(f"\n{name} dok={mrow.get('atv_dok_nr')} art={len(P['articles'])} suv={P['suvestine_from']} FLAGS={len(flags)}")
        for f in flags: print('  FLAG', f['result'], 'from art', f['from_article'], '->', f['target'], f['keys'], 'part', f['part'], '|', f['ctx'][:200])

# dates + repeats
print('\n=== dates/repeats ===')
MON = {'sausio':31,'vasario':28,'kovo':31,'balandžio':30,'gegužės':31,'birželio':30,'liepos':31,'rugpjūčio':31,'rugsėjo':30,'spalio':31,'lapkričio':30,'gruodžio':31}
tot_dates = 0; bad_dates = []
for name, P in parsed_cache.items():
    if P is None: continue
    for a in P['articles']:
        s = a['norm_text']
        for m in re.finditer(r'(sausio|vasario|kovo|balandžio|gegužės|birželio|liepos|rugpjūčio|rugsėjo|spalio|lapkričio|gruodžio)\s+(\d{1,2})\s+d\.', s):
            tot_dates += 1
            day = int(m.group(2)); mon = m.group(1)
            ym = re.search(r'(\d{4})\s+m\.\s*$', s[max(0, m.start()-14):m.start()])
            maxd = MON[mon]
            if mon == 'vasario':
                if ym:
                    y = int(ym.group(1)); maxd = 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28
                else: maxd = 29
            if day > maxd or day == 0: bad_dates.append((name, a['key'], m.group(0)))
print('dates checked:', tot_dates, 'impossible:', bad_dates[:10], 'count', len(bad_dates))

cnt = Counter(r['result'].split(':')[0] for r in results)
print('\n=== aggregate ===')
for k, c in cnt.most_common(): print(f'  {k}: {c}')
print('acts parsed:', len([p for p in parsed_cache.values() if p]), 'articles total:', sum(len(p['articles']) for p in parsed_cache.values() if p))
print('acts with suvestine marker (actualedition):', sum(1 for p in parsed_cache.values() if p and p['suvestine_from']), 'legalact-original/single:', sum(1 for p in parsed_cache.values() if p and not p['suvestine_from']))
json.dump({'per_act': per_act, 'results': results}, open(os.path.join(DATA, 'pilot_results_v2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('wrote pilot_results_v2.json')
