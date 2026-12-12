# Batch 9 — long-tail cluster adjudication (2026-12-12)

Scope: 199 `pending_manual_read` genuine_docx rows carried from batch 8
(`data/batch8_verdicts.json`), profiled by target (`scripts/batch9_profile.py`,
spot DOCX raw checks `scripts/batch9_spot.py`). Evidence: `data/batch9_verdicts.json`.

## Demoted (79 rows, manual cluster reads)

| Mechanism | Rows | Evidence |
|---|---:|---|
| wrong_target_chained_amending | 15 | titles amending amending acts (IX-2206/XIII-3390, I-480 date-chain ×5, VIII-1509/XIII-828, I-533/XII-1367, I-1489/XIV-1729, XIV-1855) |
| g11_decimal_fusion | 13 | fusion keys (IX-2206, VIII-729, IX-751, IX-785, I-533) |
| wrong_target_treaty_articles | 10 | Susitarimo/Konvencijos refs (XII-800, IX-1025, XII-2015) |
| wrong_target_register_shadowing | 8 | I-2237: citing acts amend other *registro* įstatymai; bare refs routed to Gyventojų registro |
| nested_instruction_artefact | 6 | replacement text is itself an instruction (I-678 ×3, XIV-1038, XIV-2339, I-1489/XIV-2093) |
| parts_representation_artefact | 6 | adoption DOCX raw: I-2455 art.13 heading+part1 present; VIII-1316 art.24 part 2 marked `*2.` |
| wrong_target_multi_act / centrine / pelno | 7 | IX-2537, IX-1708 multi-act laws; X-1039/XI-1338 Centrinės kredito unijos; X-457 Pelno mokesčio ctx |
| sequential_laid_out_text | 4 | refs to text laid out in citing act art.1/5 (IX-2135, XIII-986, XII-2096) |
| unnumbered_paragraph_convention | 4 | XV-258 → I-2223 15-1 parts 3–5 (parts=[] ordinal paragraphs) |
| entry_into_force_list / bibliography | 6 | IX-2152 entry enumerations; VIII-1981 Žin. title lists |

## Still pending (120 rows, 43 operative)

Scattered ≤5-row clusters, mostly unresolved heading/parts representation in
2001–2014 edition DOCXs: X-1024 ×5, VIII-1316 ×4 (art. 69 heading not found as
heading in 2001 DOCX raw text — only references), VIII-808 ×4 (art. 12 heading
0 hits in 2010 DOCX), XI-359/IX-2135/IX-785/I-1489 ×3 each, plus ~100 singletons.
No promotions (LT-013+ still open; none since LT-012 in Batch 1).

**Queue assessment:** temporal adjudication is effectively exhausted — remaining
120 rows need per-row DOCX heading archaeology (superscript/asterisk/unnumbered
formats) with near-zero expected promotion yield. Recommend closing Workstream A
here; the pending tail stays in `data/batch9_verdicts.json` for any future pass.
