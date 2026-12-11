"""Build corpus manifest from TAR index: in-force Įstatymas/Konstitucinis/Kodeksas.

Categories: base (incl. approval/codes) vs amending (pakeitimo/papildymo/pripažinimo titles).
Output: data/corpus_manifest.jsonl (one row per dokumento_id).
"""
import json, os, re
from collections import Counter

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = None
for cand in [os.path.join(BASE, 'tar_index.jsonl'), os.path.join(os.path.dirname(BASE), 'tar_index.jsonl')]:
    if os.path.exists(cand): SRC = cand; break
if not SRC: raise SystemExit('tar_index.jsonl not found')

def is_amending_title(t):
    low = (t or '').lower().strip()
    if low.startswith('dėl ') and 'įgyvendinimo' in low: return False
    return bool(low.endswith('įstatymas') and ('pakeitimo' in low or 'papildymo' in low
                or 'pripažinimo netekusiu galios' in low))

rows = []
seen_dok = Counter()
for line in open(SRC, encoding='utf-8'):
    line = line.strip()
    if not line: continue
    r = json.loads(line)
    if r.get('galioj_busena') != 'galioja': continue
    if r.get('rusis') not in ('Įstatymas', 'Konstitucinis įstatymas', 'Kodeksas'): continue
    dok = (r.get('atv_dok_nr') or '').strip()
    if dok: seen_dok[dok] += 1
    rows.append(r)

out = []
for r in rows:
    dok = (r.get('atv_dok_nr') or '').strip()
    did = r.get('dokumento_id') or ''
    if dok and seen_dok[dok] == 1:
        fname = dok
    elif dok:
        fname = dok + '__' + re.sub(r'[^A-Za-z0-9]+', '', did)[-8:]
    else:
        fname = 'nodok__' + re.sub(r'[^A-Za-z0-9]+', '', did)[-8:]
    out.append({
        'dok_nr': dok, 'dokumento_id': did, 'rusis': r.get('rusis'),
        'pavadinimas': r.get('pavadinimas') or '',
        'category': 'amending' if is_amending_title(r.get('pavadinimas')) else 'base',
        'isigalioja': r.get('isigalioja') or '', 'negalioja': r.get('negalioja') or '',
        'priimtas': r.get('priimtas') or '', 'fname': re.sub(r'[^A-Za-z0-9_.\-]+', '_', fname) + '.docx',
    })

out_path = os.path.join(BASE, 'data', 'corpus_manifest.jsonl')
os.makedirs(os.path.dirname(out_path), exist_ok=True)
with open(out_path, 'w', encoding='utf-8') as f:
    for r in out: f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('manifest rows:', len(out), Counter(r['category'] for r in out))
print('base by rusis:', Counter(r['rusis'] for r in out if r['category'] == 'base'))
print('wrote', out_path)
