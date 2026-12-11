# Batch 3 — top DOCX-genuine clusters manual reads (2026-12-11)

Scope: largest `genuine_*_docx` targets from batch 2 — I-829 (123 rows),
XIII-1162 (94), IX-743 (51). All three clusters adjudicated as **wrong-target /
artefact mechanisms**; no promotions. The underlying lookup defects were fixed
(commit `887a618`) and both corpora re-resolved.

## Cluster 1: I-829 (123 rows) — implementation-act shadowing

Citing acts (IX-1327, IX-1693, XI-971, …) amend **Vietos savivaldos įstatymas** (I-533,
TAR.D0CD0966D67F), but fuzzy target resolution matched **I-829** “Dėl Lietuvos
Respublikos vietos savivaldos įstatymo įgyvendinimo” — a 5-article implementation act
whose title stems tie the base act's (jac 0.75 incl. 'respublik', same rusis/temporal
bonuses; index order broke the tie). Every “absent” verdict is against the wrong act's
5-article table. Fix: −5 penalty for `Dėl `-prefixed titles in fuzzy scoring.

## Cluster 2: XIII-1162 (94 rows) — amending-act shadowing of ANK

Citing acts (XIV-2151, XIV-1399, …) amend ANK (XII-1869), but resolution matched
**XIII-1162**, itself a 2019 ANK-amending act (“…papildymo 510-1 straipsniu ir
589 straipsnio pakeitimo įstatymas”, 3 articles). Mechanism: target-phrase extraction
kept the trailing article number (“…kodekso 589”), so the full-phrase attempt's stem set
(jac vs XIII-1162 0.86 incl. papildym/straipsn) beat XII-1869 (jac 0.43, below the 0.5
threshold) and returned on first attempt. Fixes: cut phrase at first article number;
score all attempts globally instead of returning the first match.

## Cluster 3: IX-743 (51 rows) — G11 decimal fusions on a non-decimal act

Keys are fused instruction-point + article numbers (`2.83` = point 2 + art. 83,
`1.803`, `4.20`, …) in XI-1480/IX-2126 amendment instructions. Temporal decimal filter
missed them because IX-743 Suvestinė editions contain spurious dot-keys (`3.126`,
`6.436` from bibliography headings), marking CPK as “decimal-numbering”. All 51 rows
are G11 artefacts; none promoted.

## Fixes applied (commit 887a618, sample-9 regression identical 1817/25/3)

1. `TarIndex.lookup`: global-best scoring across all attempts (was first-match-wins).
2. `Dėl `-prefix penalty −5 (implementation acts no longer shadow base acts).
3. `target_phrase_from_title`: cut at first `\d+(-\d+)? straipsni…` mention.
4. Tests: `test_classify_v2.py` 22/22 + G10 still pass.

## Remaining backlog after fixes

Re-resolution of both corpora + temporal recheck re-run after the fixes
(counts in `data/amending_summary.json`, `data/temporal_summary.json`).
Next manual targets by genuine_docx volume should be re-ranked from the new verdicts;
expected mechanisms remaining: same-law creation variants, point-structured part refs,
and residual fuzzy mismatches (unresolved_otherlaw rows are the audit queue).

## Addendum — post-fix final counts (both corpora re-resolved, `887a618`)

- Base flags: 941 → **820** (21,300 refs). Amending flags: 14,596 → **12,979**
  (92,332 refs); unresolved-target acts 17 → **11**; refs 74 → 62.
- Temporal candidates: 14,387 → **12,847** rows; classes: temporal artefacts 4,368,
  decimal artefacts 3,619, genuine_absent 1,639, genuine_part_absent 1,357,
  genuine_repealed_before_date 118 (includes already-promoted LT-010..012 rows).
- Sample-9 resolver regression identical (1817 ok / 25 resolved / 3 flags, 1,910 refs);
  classifier tests 22/22 + G10. No new promotions from batch 3 clusters.
