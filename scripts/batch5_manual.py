"""Batch 5 manual-review dump: (1) full citing article text for XIV-3033 art50
context question; (2) all queue groups with preliminary verdict by precedence,
flagging leftovers needing manual reads."""
import json, os

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# XIV-3033 full art1 text (art50 replacement) around the enumeration sentence
p = os.path.join(B, 'extracted_corpus', 'XIV-3033.json')
A = json.load(open(p, encoding='utf-8'))
for a in A.get('articles', []):
    if a['key'] == '1':
        txt = a.get('norm_text') or ''
        i = txt.find('37 ir 45')
        print('XIV-3033 art1 around enumeration:\n', txt[max(0, i - 600):i + 600])
        i2 = txt.find('50 straipsnį')
        print('\nXIV-3033 art1 around art50 instruction:\n', txt[max(0, i2 - 200):i2 + 900])

print('\n=== preliminary verdicts (queue, excluding survivors handled manually) ===')
gs = json.load(open(os.path.join(B, 'data', 'batch5_groups.json'), encoding='utf-8'))
SURV = {('XI-216', 'VIII-1099'), ('XII-1296', 'I-172'), ('XII-2302', 'VIII-1641'),
        ('XII-2489', 'VIII-723'), ('XIII-101', 'VIII-1682'), ('XIII-149', 'IX-1904'),
        ('XIII-1972', 'VIII-1904'), ('XIII-219', 'IX-2206'), ('XIII-2254', 'IX-2152'),
        ('XIII-2338', 'IX-2206'), ('XIII-2670', 'I-1593'), ('XIII-268', 'IX-2152'),
        ('XIII-2869', 'XI-1375'), ('XIII-3023', 'IX-994'), ('XIII-3025', 'I-1175'),
        ('XIII-3390', 'IX-2206'), ('XIII-939', 'VIII-1904'), ('XIV-1258', 'XI-242'),
        ('XIV-2312', 'VIII-2032'), ('XIV-2783', 'XI-329'), ('XIV-2784', 'IX-2206'),
        ('XIV-2935', 'VIII-2032'), ('XIV-3023', 'XI-2000'), ('XIV-3033', 'VIII-1968'),
        ('XV-155', 'IX-751'), ('XV-33', 'VIII-2032'), ('XV-634', 'VIII-2032'),
        ('XV-663', 'VIII-2032')}
for g in gs:
    if g.get('excluded_promoted') or (g['act'], g['target_dok']) in SURV:
        continue
    if g['ctx_class']:
        v = g['ctx_class']
    elif g['same_law_created']:
        v = 'same_law_created?'
    elif not g['adopt_after_repeal']:
        v = 'spent_instruction?'
    else:
        v = 'LEFTOVER'
    print(f"{v:24s} x{g['count']} {g['act']} a{g['from_article']} -> {g['target_dok']} {g['keys']} "
          f"p{g['part']} adopt={g['adopt_date']} repeal={g['repeal_date']} | {(g['ctxs'][0] or '')[:130]}")
