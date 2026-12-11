# Batch 2 triage + DOCX verification — absent-at-date candidates (2026-12-11)

Scripts: `scripts/batch2_triage.py`, `scripts/batch2_verify.py`;
data: `data/batch2_triage.json`, `data/batch2_verdicts.json`.

## I-2223 quick check: closed as artefact

Aplinkos apsaugos įstatymas arts. 33/49/78/109/109-1 are unnumbered multi-paragraph
articles in every Suvestinė edition (art. 78: ~11 content paragraphs; art. 109: ~25).
Art. 37 references them ordinally (“78 straipsnio 10 dalis”, “109 straipsnio
pirmojoje, vienuoliktojoje… dalyje”) — paragraph-counting convention, not dead refs.
No promotion.

## Triage of 2,964 absent/part-absent rows (edition at adoption date)

| Triage class | Rows |
|---|---:|
| survivor_absent_at_adoption | 1,006 |
| survivor_part_absent_at_adoption | 104 |
| unnumbered_article_convention | 672 |
| suspect_wrong_target | 555 |
| same_law_created_survivor_* | 325 |
| repealer_context | 152 |
| unreliable_thin_edition | 88 |
| entry_into_force_list | 28 |
| exists_at_adoption | 23 |
| no_edition_at_adoption | 11 |

## DOCX verification of 1,110 survivors (331 editions fetched)

| DOCX verdict | Rows |
|---|---:|
| genuine_absent_docx | 730 |
| genuine_part_absent_docx | 97 |
| genuine_repealed_docx | 3 |
| extraction_artefact_docx | 246 |
| unnumbered_convention_docx | 34 |

## Why nothing promoted from batch 2

Manual spot-checks of the largest clusters show the surviving “genuine” rows are still
dominated by mechanisms the automated checks cannot settle:

- **Same-law creation (XV-258 → I-2223 15-1 pattern):** hyphenated articles absent in
  pre-adoption editions because the citing law itself inserts them; edition-DOCX absence
  is expected, not an error. The creation regex misses variant wordings.
- **Point-structured articles (I-1001 pattern):** part-absent claims against articles
  whose internal structure (unnumbered paragraphs / point lists) the parsers represent
  inconsistently between HTML tables and DOCX.
- **Residual wrong-target fuzzy matches** (suspect_wrong_target only screens by name overlap).

Promoting any of these without a full manual read per finding would repeat batch 1's
demoted classes. Batch 2 therefore closes as a **negative result with a ranked backlog**:
`data/batch2_verdicts.json` rows with `doc_verdict` genuine_* and `same_law_created=false`
are the review queue, ordered in the script output by (target, citing act).

## Recommended next session

1. Manual read of the top clusters by target (I-829: 123 rows, XIII-1162: 94, IX-743: 51
   in docx-genuine) — one target at a time against edition DOCX, ~30 min each.
2. Promote only adoption-after-repeal operative instructions (batch-1 rule).
3. Then semantic tier / bill-linting demo (HANDOFF steps 5–6).
