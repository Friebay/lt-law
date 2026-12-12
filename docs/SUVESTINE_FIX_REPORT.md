# Suvestine superscript fix (2026-12-12)

Last systematic blind spot in the temporal layer: Suvestinė provision tables
(`suvestine_targets.json`, built by `scripts/fetch_suvestine.py`) keyed
superscript-numbered articles under fused digit keys (`26²` → `262`,
`39¹` → `391`) because upstream `tekstas_lt` concatenates superscript digits,
so `temporal_recheck.py` lookups by hyphen key (`26-2`) missed them entirely.

**Fix (offline, no re-stream):** `scripts/fix_suvestine_sup.py` renames a fused
key `k` → `k[:-1]-k[-1]` only when all hold: `k` is digits (len ≥ 3),
`k` exceeds the act's maximum current article number, `k` ∉ current corpus
extraction keys, hyphen form ∈ extraction keys, and hyphen form absent from
*all* suvestine editions for that act. **1,305 renames across 160 acts**
(e.g. VIII-1835 `262→26-2`, XII-1869 ×91, IX-743 ×43, IX-2206 ×44).
`fetch_suvestine.py` also now translates literal superscript chars in
`html_to_text` for future streams. Residual risk: a genuinely-repealed
high-numbered article whose hyphen-split form was created later could be
misrenamed in old editions — guarded by the extraction/max-number conditions;
temporal class shifts below are net −148 genuine, consistent with artefact removal.

**Effect** (`temporal_recheck.py` re-run, candidates unchanged 12,083):
genuine_absent 1,230 → **995**, genuine_part_absent 1,273 → 1,357 (newly found
tables expose part lists), genuine_repealed 54 → 57;
**genuine total 2,557 → 2,409**. VIII-1835 genuine rows: 12 (batch-8 pool) → 2
(XV-844 art. 26-2 part 6; XII-594 fusion key). Classifier/sample-9/build untouched.
