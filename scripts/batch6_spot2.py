"""Batch 6 spot round 2: parse_docx on cached adoption editions (article
presence/parts + norm_text heading search); wider I-1143 enumeration context."""
import json, os, re

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = open(os.path.join(B, 'scripts', 'extract_corpus.py'), encoding='utf-8').read().split("def work(")[0]
ns = {'__file__': os.path.join(B, 'scripts', 'extract_corpus.py')}
exec(src, ns)
parse_docx = ns['parse_docx']

bv = json.load(open(os.path.join(B, 'data', 'batch2_verdicts.json'), encoding='utf-8'))['rows']

SPECS = [
    ('IX-120', 'I-528', '78'), ('XI-564', 'VIII-1835', '26-1'),
    ('IX-611', 'I-1001', '7'), ('XI-528', 'I-549', '14'),
    ('IX-2217', 'IX-1892', '11'), ('IX-564', 'VIII-1316', '69'),
    ('IX-1389', 'IX-948', '8'), ('IX-923', 'VIII-866', '4'),
    ('XIV-2340', 'I-446', '18'), ('XIV-2340', 'I-446', '30'),
]
for act, target, key in SPECS:
    rs = [r for r in bv if r['act'] == act and r['target_dok'] == target and key in (r['keys'] or [])]
    if not rs:
        print(f'no rows {act}->{target} {key}')
        continue
    r = rs[0]
    path = os.path.join(B, 'batch1_docx', f"{r['target_did']}_{r.get('suvestines_id')}.docx".replace('/', '_'))
    print(f"\n{act} -> {target} key={key} verdict={r['doc_verdict']} part={r['part']} suvid={r.get('suvestines_id')} exists={os.path.exists(path)}")
    if not os.path.exists(path):
        continue
    P = parse_docx(path)
    arts = {a['key']: a for a in P['articles']}
    print('  docx articles:', len(arts), 'key present:', key in arts)
    a = arts.get(key)
    if a:
        print('  parts:', sorted(a.get('parts', {}).keys()), 'placeholder:', a.get('placeholder'))
        print('  text_head:', (a.get('norm_text') or '')[:220].replace('\n', ' '))
    # heading search in all norm_texts
    hits = [k2 for k2, a2 in arts.items() if re.search(r'(?m)^' + re.escape(key) + r'[\.\s\-]', a2.get('norm_text') or '')]
    print('  heading-like hits in other articles:', hits[:5])
    near = sorted([k2 for k2 in arts if k2.split('-')[0].isdigit() and abs(int(k2.split('-')[0]) - int(key.split('-')[0])) <= 2]) if key.split('-')[0].isdigit() else []
    print('  neighbouring keys:', near)

print('\n=== I-1143 wider context (governing verb) ===')
cache = {}
for act, art in [('XIV-295', '12'), ('XIV-1620', '4')]:
    p = os.path.join(B, 'extracted_corpus', act + '.json')
    cache[act] = {a['key']: a for a in json.load(open(p, encoding='utf-8')).get('articles', [])}
    txt = (cache[act].get(art, {}).get('norm_text') or '').replace('\n', ' ')
    i = txt.find('16-2 straipsnio')
    print(f"\n{act} a{art}:\n", txt[max(0, i - 1100):i + 200])
