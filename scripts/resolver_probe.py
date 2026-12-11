"""Resolver phrase-fix probe: stem-identical title discrimination."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resolver.py')
src = open(_rp, encoding='utf-8').read().rsplit("\nif __name__", 1)[0]
ns = {'__file__': _rp}
exec(src, ns)
TarIndex = ns['TarIndex']; parse_date = ns['parse_date']

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def find(rel):
    for cand in [os.path.join(BASE, rel), os.path.join(os.path.dirname(BASE), rel)]:
        if os.path.exists(cand):
            return cand
    return os.path.join(BASE, rel)

idx = TarIndex(find('tar_index.jsonl'))
ref = parse_date('2011-04-21')
for phrase in [
    'Lietuvos Respublikos bankų įstatymo',
    'Lietuvos banko įstatymo',
    'Lietuvos Respublikos Lietuvos banko įstatymo',
    'Lietuvos Respublikos civilinės saugos įstatymo',
    'Lietuvos Respublikos priešgaisrinės saugos įstatymo',
    'Lietuvos Respublikos draudimo įstatymo',
    'valstybinio socialinio draudimo įstatymo',
    'Lietuvos Respublikos akcinių bendrovių įstatymo',
    'Lietuvos Respublikos energetikos įstatymo',
]:
    row, how = idx.lookup(None, None, phrase, ref_date=ref)
    print(f"{phrase!r} -> {(row or {}).get('atv_dok_nr')} via {how} | {(row or {}).get('pavadinimas', '')[:70]}")
