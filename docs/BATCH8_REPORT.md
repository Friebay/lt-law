# Batch 8 — post-resolver-fix re-triage + VIII-1835 resolution (2026-12-12)

Scope: refreshed queue on the post-fix temporal pool (2,520 absent/part-absent
rows): `batch2_triage.py` → 746 survivors; `batch2_verify.py` (331 editions):
267 extraction artefacts, 39 unnumbered, **440 genuine_docx**. Manual verdicts
carried over from batches 6–7 by row identity; new cluster adjudicated below.
Evidence: `data/batch8_verdicts.json`, scripts `scripts/batch8_*.py`.

## VIII-1835 phantom resolved: superscript numbering artefact (12 rows demoted)

ABĪ arts. 26-1/26-2 exist as **26¹ / 26²** (superscript headings): XI-354
(in force 2009-07-31) inserted „26¹ straipsnis. Akcinės bendrovės, kurios
akcijomis leista prekiauti reguliuojamoje rinkoje…“ — the heading is present in
the 2009 adoption-edition DOCX raw text (TAIS_350604) while the hyphen form
`26-1` occurs 0 times. Suvestine tables and the extractor never key superscript
articles, so every cross-reference (XI-564 instruction, X-1024-family
jurisdiction refs, XV-386 instructions) flagged genuine-absent. All 12 rows
demoted `superscript_numbering_artefact`. Same mechanism likely explains
residual hyphen-article misses elsewhere (verify artefacts for VIII-1234/I-533
spot rows already demoted by DOCX parse).

## Counts (746 survivors)

267 extraction artefacts + 39 unnumbered (verify) · 241 genuine demoted by
cluster (carryover batch6/7 codes + superscript ×12) · **199 genuine pending**
(68 operative), top targets now small: I-2237 ×8, VIII-1316 ×6, IX-2206 ×6,
VIII-729/I-796/I-480/VIII-1509/IX-751/IX-2135/X-1024/IX-785/I-1489 ×5 each.
No promotions (LT-013+ still open). Batch 9 would be long-tail clusters only —
expected yield near zero; the temporal queue is effectively exhausted modulo
the 199-row tail in `data/batch8_verdicts.json`.
