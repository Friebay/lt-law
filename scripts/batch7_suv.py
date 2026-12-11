"""Batch 7: suvestine edition history for parallel ABĮ acts — did keys
78/80 (I-528) and 26-1/26-2 (VIII-1835) ever exist, and when?"""
import json, os

B = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def find(rel):
    for cand in [os.path.join(B, rel), os.path.join(os.path.dirname(B), rel)]:
        if os.path.exists(cand):
            return cand
    return os.path.join(B, rel)

suv = json.load(open(find('suvestine_targets.json'), encoding='utf-8'))
man = {}
for l in open(os.path.join(B, 'data', 'corpus_manifest.jsonl'), encoding='utf-8'):
    m = json.loads(l)
    man[m['dok_nr']] = m

for dok in ['I-528', 'VIII-1835']:
    did = man[dok]['dokumento_id']
    eds = suv.get(did, [])
    print(f"\n{dok} did={did} editions={len(eds)} priimtas={man[dok].get('priimtas')} isigalioja={man[dok].get('isigalioja')}")
    for key in ['26-1', '26-2', '78', '80', '66', '72']:
        hits = [((e.get('from') or '')[:10], (e.get('to') or '')[:10]) for e in eds if key in e.get('articles', {})]
        if hits:
            print(f"  key {key}: in {len(hits)} editions, {hits[0]} .. {hits[-1]}")
        else:
            print(f"  key {key}: NEVER in suvestine tables")
    counts = [(e.get('from') or '')[:10] for e in eds]
    print('  first editions:', counts[:3], 'last:', counts[-3:] if counts else [])
    sizes = [(len(e.get('articles', {})), (e.get('from') or '')[:10]) for e in eds]
    print('  min/max edition sizes:', min(sizes) if sizes else None, max(sizes) if sizes else None)
