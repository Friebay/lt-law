# Batch 7 — pending-cluster adjudication (parallel ABĮ, treaty refs, multi-act) (2026-12-11)

Scope: 286 `pending_manual_read` genuine_docx rows from batch 6
(`data/batch6_verdicts.json`) → 80 demoted by hand-verified cluster, 206 pending.
Scripts: `scripts/batch7_*.py`; evidence: `data/batch7_verdicts.json`.

## Demoted (80 rows)

| Cluster | Rows | Verdict / evidence |
|---|---:|---|
| IX-1997, X-1526, X-1809, XII-2732, VIII-667 (key 45) | 37 | `wrong_target_treaty_articles` — ctx markers Konvencijos/Protokolo/Susitarimo ("Protokolo 29 straipsnio", "Susitarimo 9 straipsnio", Schengen sienų kontrolės 45 straipsnis) |
| I-528 | 16 | `wrong_target_parallel_act` — I-528 suvestine (16 editions) and 1994 DOCX never exceed 51 articles; cited keys 54/66–72/78/80 exist in parallel ABĮ VIII-1835 suvestine (key 78 in all 58 editions, 80 in 2001–2002). IX-120 (2000-12) adopts against VIII-1835 numbering (adopted 2000-07, in force 2001-07) |
| IX-1737 (non-X-1324) | 8 | `wrong_target_generic_draudimo` — X-475/XI-1671/XI-640/XII-741/XII-1392 amend other draudimo acts (VSD, IX-1904, TPVCAPD) |
| VIII-1159 | 6 | `wrong_target_multi_act` — IX-2538 amends 5+ laws article-by-article; bare refs misrouted to Ūkininko ūkio |
| VIII-866 (keys ≠4) | 6 | `wrong_target_nested_abi_refs` — ABĮ-numbered refs inside amended VIII-866 art. 3 text (IX-923/IX-656) |
| I-480 (fusion keys) | 5 | `g11_decimal_fusion` — `1.68-1` etc. |
| IX-1737 (X-1324) | 2 | `entry_into_force_list` — "reikalavimai tampa privalomi nuo…" |

Closed by batch-6 verification (correction to batch-6 hypothesis): XII-1869/ANK —
all 36 survivors were `extraction_artefact_docx` (articles present in adoption DOCXs);
no pending ANK rows remain.

## Still pending (206 rows, 71 operative)

Top: VIII-1835 ×12 (arts. 26-1/26-2: absent from all 58 suvestine tables, from the
2009 adoption DOCX raw text (0 occurrences), and from current extraction; present
only in current-DOCX amendment footnotes — XI-564/XV-386 creation-vs-phantom
unresolved), VIII-1316 ×6 (art. 69 heading / art. 24 parts representation in old
DOCXs), IX-2206 ×6, I-796 ×5, I-480 key-4 date-chain ×5 (2006–2008 sequential
amendments to 4(4)), IX-751 ×5, IX-2135 ×5, X-1024 ×5, IX-785 ×5, I-1489 ×5.
Ranked list in `data/batch7_verdicts.json`.

## Regressions

Classifier 22/22 + G10 PASS; no resolver/Lean changes in batch 7.
Promotions: **0** (LT-013+ still open).
