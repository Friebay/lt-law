import json, re, os
from collections import Counter
BASE = os.path.join(os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'extracted_v1')
src = open(r'extractor.py', encoding='utf-8').read().split("if __name__ == '__main__':")[0]
ns = {}; exec(src, ns)
classify_at = ns['classify_at']
ACTS = ns['ACTS']
data = {a: json.load(open(os.path.join(BASE, a + '.json'), encoding='utf-8')) for a in ACTS}
artsets = {a: {x['key'] for x in data[a]['articles']} for a in ACTS}

print('=== list references (members checked, targets in sample9) ===')
LIST_RE = re.compile(r'(?<![\d.])((?:\d+(?:\.\d+)?(?:-\d{1,2})?\s*,\s*)+\d+(?:\.\d+)?(?:-\d{1,2})?)\s+straipsni(?:ų|ai|uose|ius)\b')
for a in ACTS:
    lt = lm = 0; broken = []
    for art in data[a]['articles']:
        s = art['norm_text']
        for m in LIST_RE.finditer(s):
            target = classify_at(s, m.start(), a)
            if target not in artsets: continue
            mems = []
            for part_ in m.group(1).split(','):
                mm = re.match(r'\s*(\d+(?:\.\d+)?)(?:-(\d{1,2}))?\s*$', part_)
                if mm: mems.append(f"{mm.group(1)}-{mm.group(2)}" if mm.group(2) else mm.group(1))
            lt += 1; lm += len(mems)
            for mem in mems:
                if mem not in artsets[target]:
                    broken.append((target, mem, art['key'], re.sub(r'\s+', ' ', s[max(0,m.start()-70):m.end()+30])))
    print(f'{a}: lists={lt} members={lm} broken={len(broken)}')
    for b in broken[:6]: print('   LISTBROKEN', b)

print('\n=== impossible dates (LT format, DOCX norm_text) ===')
MON = {'sausio':31,'vasario':28,'kovo':31,'balandžio':30,'gegužės':31,'birželio':30,'liepos':31,'rugpjūčio':31,'rugsėjo':30,'spalio':31,'lapkričio':30,'gruodžio':31}
tot = 0
for a in ACTS:
    bad = []; n = 0
    for art in data[a]['articles']:
        s = art['norm_text']
        for m in re.finditer(r'(sausio|vasario|kovo|balandžio|gegužės|birželio|liepos|rugpjūčio|rugsėjo|spalio|lapkričio|gruodžio)\s+(\d{1,2})\s+d\.', s):
            n += 1; day = int(m.group(2)); mon = m.group(1)
            ym = re.search(r'(\d{4})\s+m\.\s*$', s[max(0,m.start()-14):m.start()])
            maxd = MON[mon]
            if mon == 'vasario':
                if ym:
                    y = int(ym.group(1)); maxd = 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28
                else: maxd = 29
            if day > maxd or day == 0: bad.append((art['key'], m.group(0)))
    tot += n
    print(f'{a}: dates={n} impossible={bad}')
print('total dates:', tot)

print('\n=== repeated adjacent words (whitespace-only, excl. heading-title zone) ===')
for a in ACTS:
    reps = []
    for art in data[a]['articles']:
        s = art['norm_text']
        toks = list(re.finditer(r'[A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž]+', s))
        for x, y in zip(toks, toks[1:]):
            if s[x.end():y.start()].strip() != '': continue
            if x.group(0).lower() != y.group(0).lower() or len(x.group(0)) < 2: continue
            if y.start() < 140: continue  # heading title + first word zone
            reps.append((art['key'], y.group(0).lower(), re.sub(r'\s+', ' ', s[max(0,x.start()-60):y.end()+40])))
    print(f'{a}: genuine repeats={len(reps)}')
    for r in reps[:5]: print('   ', r)

print('\n=== summary counts ===')
tot_refs = sum(v['validation']['refs_total_extracted'] for v in data.values())
tot_part = sum(v['validation']['with_part'] for v in data.values())
print('articles:', {a: len(data[a]['articles']) for a in ACTS}, 'total:', sum(len(data[a]['articles']) for a in ACTS))
print('single+range refs extracted:', tot_refs, 'with part:', tot_part)
print('broken:', sum(len(v['validation']['broken']) for v in data.values()), 'part_bad:', sum(len(v['validation']['part_bad']) for v in data.values()))
