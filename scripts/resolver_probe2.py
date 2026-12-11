"""Debug civilinės saugos fuzzy scores (post-fix) for I-523/XI-635/IX-1225."""
import os, sys
_rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resolver.py')
src = open(_rp, encoding='utf-8').read().rsplit("\nif __name__", 1)[0]
ns = {'__file__': _rp}
exec(src, ns)
TarIndex = ns['TarIndex']; parse_date = ns['parse_date']
content_stems = ns['content_stems']; raw_tokens = ns['raw_tokens']

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def find(rel):
    for cand in [os.path.join(BASE, rel), os.path.join(os.path.dirname(BASE), rel)]:
        if os.path.exists(cand):
            return cand
    return os.path.join(BASE, rel)

idx = TarIndex(find('tar_index.jsonl'))
ref = parse_date('2011-04-21')
phrase = 'Lietuvos Respublikos civilinės saugos įstatymo'
want = content_stems(phrase)
print('want:', want)
for dok in ['I-523', 'XI-635', 'IX-1225']:
    for r in idx.by_dok_nr.get(dok, [])[:3]:
        stems = content_stems(ns['base_title'](r.get('pavadinimas') or ''))
        di = parse_date(r.get('isigalioja')); dn = parse_date(r.get('negalioja'))
        print(dok, '|', (r.get('pavadinimas') or '')[:70], '| rusis:', r.get('rusis'),
              '| stems:', sorted(stems), '| isig:', di, 'negal:', dn,
              '| raw_overlap:', len(raw_tokens(phrase) & raw_tokens(r.get('pavadinimas') or '')))
row, how = idx.lookup(None, None, phrase, ref_date=ref)
print('lookup ->', (row or {}).get('atv_dok_nr'), how)
