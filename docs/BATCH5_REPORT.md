# Batch 5 — temporal adjudication, Q1 repealed-before-date + I-2882 probe (2026-12-11)

Scope per PLAN workstream A: (1) all 122 `genuine_repealed_before_date` rows
(post-chase temporal pool) → **112 groups** (citing × article × target × key × part),
each checked against adoption date, citing context in the official extracted text,
and — for 25 candidate groups — the edition DOCX valid at adoption (fetched via
`suvestines_id` actualedition URLs, cached in `batch5_docx/`, gitignored);
(2) bounded probe of the I-2882 cluster. Scripts: `scripts/batch5_group.py`,
`scripts/batch5_review.py`, `scripts/batch5_verify.py`, `scripts/batch5_manual.py`,
`scripts/batch5_probe2882.py`, `scripts/batch5_report.py`; evidence:
`data/batch5_groups.json` (pre-fix snapshot), `data/batch5_docx_checks.json`,
`data/batch5_verdicts.json`.

## Result: 0 promotions (112 groups / 122 rows)

| Verdict | Groups (rows) | Meaning |
|---|---:|---|
| extraction_artefact_present_in_docx | 24 (26) | cited part live in adoption-edition DOCX; suvestine table marks whole article placeholder |
| entry_into_force_list | 21 (25) | final-provision enumerations ("Šis įstatymas, išskyrus …, įsigalioja …") |
| repealer_context | 21 (22) | citing text itself repeals ("Pripažinti netekusia galios…") |
| spent_instruction | 15 (16) | adoption before repeal (incl. XI-1480, XIV-785 — batch-1 adjudicated) |
| bibliography_title_internal | 9 (9) | article numbers inside enumerated amending-law titles (IX-2085 ×7 groups, X-1685 ×2) |
| wrong_target_eu_visa_code | 5 (7) | EU Visa Code refs resolved to IX-2206 art. 16 |
| excluded_already_promoted | 3 (3) | LT-010 (XII-1818→IX-994 149/150), LT-011, LT-012 |
| unnumbered_convention | 3 (3) | batch-1 adjudicated (XIII-268, XII-2488, XIV-2783) |
| same_law_repealer_transitional | 3 (3) | batch-1 adjudicated (XIV-1732, XV-348 ×2) |
| renumbering_instruction | 3 (3) | part renumbered by preceding point of same law (XII-2427 ×2 batch-1, XI-1987) |
| same_law_restoration / future_effect_restoration / occurrence_theorem_only_LT007 | 1 each | batch-1 adjudicated (XIII-101, XV-663, XV-155) |
| transitional_application | 1 (1) | XII-2489 → VIII-723 art. 64(1): part 1 text in adoption DOCX is "Neteko galios nuo 2015-04-21"; citing sentence is a transitional cohort clause — closest call, demoted per batch-1 transitional precedent |
| wrong_target_self_reference | 1 (1) | XIV-3033: "Šio įstatymo … 37 ir 45 straipsnių" = citing act's own arts, misresolved to VIII-1968 |

DOCX-verified artefact mechanism (25 groups fetched, 24 verdicts above + XII-2489):
suvestine HTML tables flag an **article** placeholder when e.g. part 1 was repealed,
while the cited part is live — incl. IX-2206 art. 2 part 17-1 (all four citing acts
XIII-382/XIII-3412/XIV-816/XIV-1277), VIII-1641 art. 2 part 13, IX-1904 art. 3 part 8,
IX-994 art. 110 part 1, XI-2000 art. 13 part 5. The batch-1 same-law heuristic
(`Papildyti … <key>`) also false-positives on part-supplements
("Papildyti 42 straipsnio 1 dalį 6 punktu") — all such groups were DOCX-checked.

## Root-cause fix applied (threshold met: ≥3 groups, ≥20 rows, localised)

`scripts/temporal_recheck.py`: placeholder branch now skips the
`genuine_repealed_before_date` classification when the cited part is listed in the
suvestine article's `parts`. Re-run (12,185 candidates, all other classes identical):

- `genuine_repealed_before_date`: 122 → **65**; `temporal_artefact_exists_at_date`: 4,374 → 4,431
- genuine total: 2,894 → **2,837** (absent 1,399 + part-absent 1,373 + repealed 65)

Regression contracts intact: classifier 22/22 + G10, sample-9 resolver counts
unchanged (1817/25/3 in existing `resolver_v1_results.json`; resolver untouched),
`lake build` 46 jobs OK. Note: the 65 remaining repealed rows are **not** all
adjudicated here — article-level placeholder rows (part not listed) still need
manual reads in a future batch; this batch's verdicts cover the pre-fix 122-row pool.

## I-2882 probe (156 genuine rows: 140 part-absent, 16 absent)

14 sampled rows (XII-1977, IX-1311, IX-371, XI-1916, XIII-3215, XIV-1714, XIV-204,
XIV-3057, IX-1458, VIII-1045, VIII-1097 × keys 3/10/20/22/23/26/28): every sampled
article has `parts=[]` in the current extraction **and** in every suvestine edition,
while citing instructions amend ordinal parts ("Pakeisti 3 straipsnio 2 dalį…").
Verdict for the cluster: **unnumbered_paragraph_convention** (I-2223 class) — the
extractor does not split ordinal paragraphs into parts for this act. Not fixed
in-batch (extractor change + full re-extraction is out of scope); 156 rows demoted
as a cluster. I-678 remainder and I-549 deferred to next batch per plan (multi-target
question first for I-678).

## Baseline (pre-batch)

`lake build` 46 jobs OK; `test_classify_v2.py` 22/22 + G10 PASS; sample-9 counts
1817 ok / 25 resolved / 3 flags / 1910 refs (existing results file).
