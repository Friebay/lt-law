# Batch 4 — re-triage + top-cluster manual reads (2026-12-11)

Method: `scripts/batch2_triage.py` + `scripts/batch2_verify.py` re-run on the
post-fix temporal pool, then manual reads of the largest DOCX-genuine clusters
(`scripts/batch4_explore.py` pattern; evidence `data/batch2_verdicts.json`).

## Triage (2,996 absent/part-absent rows)

survivor_absent 870 + survivor_part_absent 115; demoted: unnumbered convention 862,
suspect_wrong_target 569, same_law_created 236, repealer 160, unreliable thin edition 101,
entry lists 29, exists/no-edition 54. DOCX verification of 985 survivors:
genuine_absent 575, genuine_part_absent 107, genuine_repealed 3,
extraction artefacts 246, unnumbered 39, fetch fails 2.

## Top clusters — all adjudicated artefacts, 0 promotions

| Target | Rows | Mechanism (verified manually) |
|---|---:|---|
| IX-743 (CPK) | 51 | G11 decimal fusions (`2.83` = point 2 + art. 83); CPK has 0 dot-keys in current corpus. Temporal decimal filter was fooled by spurious dot-keys (`3.126`) in CPK Suvestinė HTML |
| XIV-598 | 49 | Wrong target: ANK-amending act (8 arts) shadowing ANK XII-1869 for XIV-1448/XIV-2305 refs |
| I-678 | 39 | Multi-target amending law: X-273 amends both Lietuvos banko įstatymas (max art. 58 in every edition) and Bankų įstatymas (arts. 64–72 refs belong there); single-target resolution misroutes the second act |
| XIV-2662 | 36 | Wrong target: ANK-amending act (9 arts) shadowing ANK for XIV-2852 refs |
| XIII-2077 | 30 | Wrong target: refs quote IX-2206 art. 22-1 („Dėl užsieniečių teisinės padėties“), resolved to Asmenų perkėlimo įstatymas |
| XV-732 | 24 | Wrong target: ANK-amending act (16 arts) shadowing ANK for XV-1144 refs |

## Root-cause fix: chained amendments (commit 0a77ce2)

XIV-1448/XIV-2852/XV-1144 titles cite the *previous amending act's* number
(“ANK … pakeitimo įstatymo Nr. XIV-598 5 straipsnio pakeitimo įstatymas”).
`amending_target_row` now (1) tries all `Nr.` candidates preferring non-amending
base acts, and (2) chases one hop: if the resolved target is itself amending,
resolve *its* target (XV-732 → ANK XII-1869 verified offline). Both corpora
re-resolved + temporal recheck re-run after the fix (final counts in
`data/amending_summary.json` / `data/temporal_summary.json` addendum below).

## Addendum — post-fix re-resolution (chase fix, both corpora consistent)

- Amending flags: 12,979 → **12,317** (92,332 refs); target_not_yet_in_force 759 → 269.
- Temporal candidates: 12,847 → **12,185**; genuine total 3,114 → **2,894**
  (absent 1,399; part-absent 1,373; repealed-before-date 122 incl. promoted LT-010..012 rows).
- No new promotions from batch 4 clusters; backlog re-ranked in `data/temporal_summary.json`.

## Remaining backlog honesty

Genuine_docx survivors are dominated by: multi-target amending laws (single-target
assumption), chained-amendment shadowing (now chased), G11 fusions on non-decimal
acts, unnumbered-paragraph ordinal refs (I-2223 class), and same-law creations.
Further promotions require per-finding manual reads; expected yield is low
(single digits per hundred rows, cf. batch 1: 3/103). The ranked queue is
`data/batch2_verdicts.json` (genuine_* rows, `same_law_created=false` first).
