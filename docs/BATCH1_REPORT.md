# Batch 1 adjudication — repealed-before-date candidates (2026-12-11)

Scope: all 103 `genuine_repealed_before_date` temporal rows → **96 distinct groups**
(citing act × article × target provision). Each group checked against the target
act's edition DOCX valid at the citing date (fetched via `suvestines_id`
actualedition URLs) and the citing sentence in the official extracted text.
Scripts: `scripts/batch1_group.py`, `scripts/batch1_verify.py`, `scripts/batch1_review.py`;
evidence: `data/batch1_verdicts.json`.

## Verdict counts (96 groups)

| Verdict | Groups | Meaning |
|---|---:|---|
| extraction_artefact_present_in_docx | 30 | provision live in edition DOCX (HTML table bleed/miss) |
| genuine_repealed_docx | 28 | placeholder in edition DOCX — adjudicated below |
| repealer_context | 21 | citing text itself repeals the provision (`Pripažinti netekusia…`) |
| entry_into_force_list | 7 | delayed-entry enumerations in final provisions |
| wrong_target_eu_visa_code | 5 | EU Visa Code refs resolved to IX-2206 art. 16 |
| genuine_part_absent_docx | 4 | part absent in edition DOCX — adjudicated below |
| bibliography_title_internal | 1 | ref inside a cited amending law's title |

## Promoted to verified errors (adoption after repeal, operative context)

| ID | Citing | Broken ref | Evidence |
|---|---|---|---|
| LT-010 | XII-1818 (2015) art. 87 → BVK 149/150 | inserted BVK text references arts. repealed 2010-03-01 (2015 edition placeholders; absent today) |
| LT-011 | XIV-635 (2021) art. 60 → IX-2135 art. 63(3) | part 3 absent in 2021 edition and current corpus (parts 1–2 only) |
| LT-012 | XIV-2406 (2023-12-19) → VIII-450 art. 11 | art. 11 repealed 2023-09-01 (by XIV-1732); XIV-2406 inserted text still references its points 1–4 |

Theorems in `LtLaw/RepertiBatch1.lean` (Gen modules IX994/IX2135/VIII450);
`lake build` 46 jobs OK. XV-155 → PVM 122(3) added as theorem-only occurrence of LT-007.

## Demoted genuine-looking groups (28) — adjudication reasons

- **Spent instructions (adoption before repeal):** XI-1480 → CPK 169/170/563/564 (adopted
  2011-06-21; repeals 2012-07-01/2014-01-01 by XII-72 etc. — amendments were live when made;
  placeholders remain today because the later repeal removed the articles, not because
  XI-1480 erred). XIV-785 → ANK 591 ×4 similarly adopted 2021-12-16, repeal 2023-06-01 —
  demoted to backlog (consolidated retention; post-2023 insertions unverified).
- **Same-law repealer / transitional:** XIV-1732 → VIII-450 art. 11 (XIV-1732 *is* the
  repealing act, effective its own entry date); XV-348 → IX-1691 art. 6 (3)(6)
  (XV-348 repeals art. 6 itself; transitional refs).
- **Entry-into-force lists (11 groups):** XIII-1858, XIII-2338, XIII-2869, XIII-3390,
  XIV-1258, XIV-1262, XIV-2784, XIV-2312, XIV-2935, XV-33, XV-634 — delayed-entry
  enumerations quoting target final provisions.
- **Unnumbered-article convention (3):** XII-2488/XIII-268 → IX-2152 art. 4(1),
  XIV-2783 → XI-329 art. 23(1) — single-paragraph articles referenced as “1 dalis”.
- **Future-effect restoration:** XV-663 → VIII-2032 art. 4(8) (art. 4 deferred-entry saga
  2022–2027; amending it pre-entry is sequential drafting).
- **Renumbering instruction:** XII-2427 → I-1340 art. 2 part 24 (part created by the
  previous point of the same law).
- **Same-law restoration:** XIII-101 → VIII-1682 art. 29(3) (art. 29 live today; citing
  law amends art. 29 itself).

## Method note (for batch 2: absent-at-date, 2,964 rows)

The decisive checks were: (1) citing-act adoption date vs repeal date (not consolidated
edition date), (2) edition DOCX via `suvestines_id` instead of HTML tables, (3) context
class (repealer/entry/bibliography/unnumbered), (4) sequential same-law amendments.
Expect the same artefact mechanisms to dominate absent-at-date rows; promote only
adoption-after-repeal operative citations.
