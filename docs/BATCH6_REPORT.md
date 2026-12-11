# Batch 6 — Q2 re-triage + top-cluster manual reads (2026-12-11)

Scope: residual repealed pool first — **0 unadjudicated rows** (all 65 post-fix
`genuine_repealed_before_date` rows were adjudicated in batch 5). Q2 then re-run
on the current pool: `scripts/batch2_triage.py` (2,772 absent/part-absent rows →
805 survivors) + `scripts/batch2_verify.py` (348 edition DOCXs fetched/cached):
267 extraction artefacts, 39 unnumbered-convention, **497 genuine_docx**
(384 absent, 110 part-absent, 3 repealed). Manual cluster reads below;
evidence: `data/batch6_verdicts.json`, scripts `scripts/batch6_*.py`.

## Result: 0 promotions; 211 genuine rows demoted by cluster, 286 pending

| Cluster (target) | Rows | Verdict / mechanism (hand-verified) |
|---|---:|---|
| IX-743 (CPK) | 51 | `g11_decimal_fusion` — keys `1.803`, `2.83`… = instruction point + article (XI-1480 ×41, IX-2126, XI-2090, IX-2171); CPK spurious dot-keys fooled the temporal filter (batch-4 class, re-confirmed) |
| I-678 | 37 demoted (+3 pending) | `wrong_target_banku_shadowing` — citing acts amend **Bankų įstatymas** (IX-2085); I-678 is *Lietuvos banko* įstatymas (max art. 58; 97/204 pool rows cite keys >58). Root cause in `resolver.py`: stemmer maps `banko`→`bank` and `bankų`→`bank`, and STOP stems (`lietuv`, `republik`) make both titles stem-identical `{bank, įstatym}`. Fix deferred to lemmatizer work (Workstream B): change is small but validation surface is corpus-wide re-resolution |
| XIII-2077 | 30 | `wrong_target_ix2206_shadowing` — refs quote „Dėl užsieniečių teisinės padėties“ (IX-2206, incl. art. 22-1 ×24) |
| IX-118 + IX-1892/IX-948 | 25 | `wrong_target_amending_shadowing` — targets are themselves amending acts (IX-118 Patentų supplement; IX-1892/IX-948 2–3-article DOCXs); refs belong to base acts (KASOKT for X-662 rows) |
| IX-1225 | 16 | `wrong_target_civiline_neighbour` — all citing acts amend Civilinės saugos įstatymas; resolved to Priešgaisrinės saugos (IX-1225) |
| XIII-1127 | 14 | `wrong_target_amending_shadowing_ck` — target is a CK-amending act; refs are to CK 6.228-x (XIV-885 etc.) |
| XIV-164 | 13 | `wrong_target_treaty_articles` — XIV-3024 refs to „Susitarimo 598/599…“ (EU–UK agreement), not XIV-164 |
| I-1001 | 11 | `point_structured_parts` — adoption DOCX parts list ≠ referenced dalys (e.g. art. 7 parts parsed [1,2], instruction amends 3 dalies 1 punktą); batch-2 pattern |
| I-446 (chained) | 5 | `wrong_target_chained_amending` — XIV-2338/XIV-2445/XV-357 amend amending acts; instructions sit inside quoted text |
| VIII-1756 | 5 | `g11_decimal_fusion` — `1.26-2` etc. (XI-1141) |
| I-1143 | 3 | `occurrence_of_LT009` — XIV-295/XIV-582/XIV-1620 insert the art. 26(13) enumeration incl. repealed 16-2; same locus as LT-009, no new entry (XV-155 pattern) |
| I-446 (XIV-2340 a5) | 2 | `nested_instruction_artefact` — replacement text is itself "Pakeisti 40 straipsnio…" |

Pending backlog (286 genuine rows, 80 operative): parallel-ABĮ acts I-528 (16) /
VIII-1835 (12: arts. 26-1/26-2 absent in both current texts and in 2009 DOCX —
same-law creation vs parallel-act shadowing unresolved), XII-1869 art. 589
jurisdiction enumerations (approval-annex parse suspected), IX-1737 (mixed
draudimo wrong-targets + genuine 55-x creations), VIII-866 (heading-parse miss
suspected), VIII-1316 art. 69, I-480, IX-1997, X-1526, XIV-2340 a10 (I-446
parts 6–7 representation). Next manual targets by volume are in
`data/batch6_verdicts.json` (`batch6_verdict = pending_manual_read`).

## Regressions

Classifier 22/22 + G10 PASS; `lake build` 46 jobs OK; resolver untouched in
batch 6 (sample-9 counts unchanged). Promotions: **0** (LT-013+ still open).
