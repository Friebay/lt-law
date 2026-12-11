# Workstream C deep semantic pilot — Darbo kodeksas (2026-12-12)

Scoped pilot per PLAN §C: one code (DK, XII-2603, 257 extracted articles),
double-read extraction (`scripts/semantic_dk.py`: pass A `(toliau – TERM)`
markers + pass B dash/`suprantama kaip` definitions; `scripts/semantic_dk2.py`:
broad numeric-period scan). Evidence: `data/semantic_dk.json`.

## Result: negative — no verified conflicts in DK

- **Definitions extracted:** 53 (17 marker-based + dash definitions), 53 distinct terms.
- **Duplicate definitions:** 0 candidates at lemma-set Jaccard < 0.7 (pilot4's
  corpus-wide sentence-aligned check also found 0 DK groups).
- **Circular definitions:** 7 two-cycles flagged by term-mention graph, all
  hand-read as benign role cross-references: *verslo perdavėjas ↔ verslo perėmėjas*
  (defined in one transfer sentence, DK art. 51) and the *laikinasis darbuotojas /
  laikinojo įdarbinimo įmonė / laikinojo darbo naudotojas / laikinojo darbo sutartis*
  cluster (DK art. 72 role definitions referencing each other by name).
- **Deadline/obligation numerics:** grouped manual read of period sentences
  (įspėjimas, pranešimas, atostogos, viršvalandžiai, nutraukimas, pateikimas):
  internally consistent — atostogų conversions agree (20/24 darbo dienų = 4 sav.;
  25/30 = 5 sav.; dalies minimumas 10/12 = 2 sav.), išbandymo gradacijos coherent
  (3 mėn. bendras; ≤6 mėn. didelio atlyginimo; proporcingas terminuotoms <6/<12 mėn.),
  5 darbo dienų response periods uniform. Entry-date scan (Workstream B) clean for DK.

## Lean artifact (consistency, not conflicts)

`LtLaw/SemanticDK.lean` (48-job build OK): five `decide` theorems over constants
hand-verified against DK arts. 36/119/126/128 — atostogų konversijos
(20=4·5, 24=4·6, 25=5·5, 30=5·6, 10=2·5, 12=2·6), išbandymo lubos (3 ≤ 6),
viršvalandžių lubos (8 ≤ 12 ≤ 52·12 vs 180 val./metus cap structure).
No conflict theorems: none were found to prove. DK appears unusually clean
(recent consolidated recodification, 2016) — a negative result consistent with
Batches 2–4 and the pilot4 duplicate check (14 groups corpus-wide, ≥12 artefacts).

Next semantic targets if pursued: ANK (791 articles, approval-annex parse issues)
or CK definitions; expected yield remains low per finding-hour.
