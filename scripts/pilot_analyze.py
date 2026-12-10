import json, re, os, zipfile, urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PILOT = os.path.join(BASE, 'pilot')
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extractor.py'), encoding='utf-8').read().split("if __name__ == '__main__':")[0]
ns = {}; exec(src, ns)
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
fetch_rinkimai()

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

sel = json.load(open(os.path.join(BASE, 'pilot_selection.json'), encoding='utf-8'))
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
    d = json.load(open(os.path.join(BASE, 'extracted_v1', a + '.json'), encoding='utf-8'))
    sample9[a] = {x['key']: x for x in d['articles']}

# TAR index for otherlaw resolution (reuse resolver TarIndex/identifiers)
rsrc = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resolver.py'), encoding='utf-8').read().rsplit("\nif __name__", 1)[0]
rns = {}; exec(rsrc, rns)
idx = rns['TarIndex'](os.path.join(BASE, 'tar_index.jsonl'))
identifiers = rns['identifiers']; parse_date = rns['parse_date']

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
            target = classify_at(s, st, name)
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
                row, how = idx.lookup(dok, quoted, phrase)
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
            else:
                rec['result'] = f'classified_{target}'
            results.append(rec)
            if not rec['result'].startswith(('ok_', 'resolved_', 'eu', 'konst')):
                flags.append(rec)
    per_act[name] = {'dok_nr': mrow.get('atv_dok_nr'), 'title': (mrow.get('pavadinimas') or '')[:70],
                     'suvestine_from': P['suvestine_from'], 'articles': len(P['articles']),
                     'dup_headings': len(P['articles']) - len({x['key'] for x in P['articles']}), 'flags': len(flags)}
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
json.dump({'per_act': per_act, 'results': results}, open(os.path.join(BASE, 'pilot_results.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('wrote pilot_results.json')
