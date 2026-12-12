# Extractor normalization fix (2026-12-12)

Root-cause fix for superscript/asterisk heading misses found in Batches 7–8:

- `scripts/extractor.py:heading_key` — literal Unicode superscript digits
  (`26¹ straipsnis`) are now expanded into superscript runs before parsing,
  normalising to hyphen keys (`26-1`). Previously the base parsed as `26¹`
  and failed the `\d+` fullmatch, so such articles were invisible to the
  resolver (ABĪ 26¹/26² inserted by XI-354, 2009-07-31).
- Asterisk-marked part paragraphs (`*2. …`, e.g. Valstybės tarnybos įstatymas
  art. 24) accepted in `is_part_start` (extractor.py) and the part regex in
  `scripts/extract_corpus.py`.

## Validation

- Probes: VIII-1835 current DOCX now yields keys `26-1`/`26-2` (99 articles, was 97);
  2009 edition (TAIS_350604) yields `26-1`; VIII-1316 (2008) art. 24 parts 1–5.
- Sample-9: re-extracted + re-resolved vs pre-fix backup — **0 differing rows**
  (1817 ok / 3 flags intact; sample-9 codes don't use superscript headings).
- Classifier 22/22 + G10 PASS (resolver code untouched by this change).

## Corpus-wide effect (both corpora re-extracted + re-resolved)

| Metric | Before | After |
|---|---:|---:|
| Base articles / refs / flags | 26,405 / 21,300 / 771 | 26,408 / 21,308 / **767** |
| Amending articles / flags | 69,472 / 12,281 | 69,473 / **12,265** |
| Temporal candidates / genuine | 12,101 / 2,574 | 12,083 / **2,557** (absent 1,230, part-absent 1,273, repealed 54) |

Superscript-numbered articles are rare in the corpus (+4 articles), so the
aggregate effect is small; the fix's value is correctness for the affected acts
(ABĪ 26¹/26² and peers) and for future edition checks. Batch 8/9 verdict files
stand per-row; queue counts superseded by `data/temporal_summary.json`.
