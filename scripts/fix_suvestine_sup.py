"""Offline fix for suvestine_targets.json superscript-fused article keys.

Upstream Suvestinė tekstas concatenates superscript digits (26¹ -> '262',
39¹ -> '391'), so provision tables key those articles under fused 3-4 digit
keys that temporal_recheck never matches (it looks up '26-1').
Safe rename rule (per dokumento_id, using current corpus extraction as ground
truth for which hyphen keys exist):
  fused key k (digits, len>=3) renamed to f"{k[:-1]}-{k[-1]}" iff
  k not in extraction keys, hyphen form in extraction keys, and hyphen form
  absent from ALL suvestine editions for that act.
Dry-run by default; --apply writes suvestine_targets.json in place.
"""
import json, os, re, sys

BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def find(rel):
    for cand in [os.path.join(BASE, rel), os.path.join(os.path.dirname(BASE), rel)]:
        if os.path.exists(cand):
            return cand
    return os.path.join(BASE, rel)

def main():
    apply = '--apply' in sys.argv
    suv = json.load(open(find('suvestine_targets.json'), encoding='utf-8'))
    cand = json.load(open(os.path.join(BASE, 'data', 'candidate_targets.json'), encoding='utf-8'))
    rev = {v: k for k, v in cand.items()}
    total_renames = 0
    acts_touched = 0
    for did, eds in suv.items():
        dok = rev.get(did)
        if not dok:
            continue
        p = os.path.join(BASE, 'extracted_corpus', dok + '.json')
        if not os.path.exists(p):
            continue
        E = {a['key'] for a in json.load(open(p, encoding='utf-8'))['articles']}
        S = set()
        for e in eds:
            S.update(e.get('articles', {}).keys())
        renames = {}
        max_base = max((int(re.match(r'\d+', x).group()) for x in E if re.match(r'\d+', x)), default=0)
        for k in S:
            if k.isdigit() and len(k) >= 3 and k not in E and int(k) > max_base:
                hy = f"{k[:-1]}-{k[-1]}"
                if hy in E and hy not in S:
                    renames[k] = hy
        if renames:
            acts_touched += 1
            total_renames += len(renames)
            if apply:
                for e in eds:
                    arts = e.get('articles', {})
                    for old, new in renames.items():
                        if old in arts and new not in arts:
                            arts[new] = arts.pop(old)
            print(f"{dok}: {len(renames)} renames e.g. {list(renames.items())[:4]}")
    print(f"acts touched: {acts_touched}, total key renames: {total_renames}, apply={apply}")
    if apply:
        json.dump(suv, open(find('suvestine_targets.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        print('wrote suvestine_targets.json')

if __name__ == '__main__':
    main()
