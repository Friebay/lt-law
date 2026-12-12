# Handoff — LtLaw status, reproduction, next steps

_Last updated: 2026-12-11 (16-hour run complete: classifier v2, full base+amending
corpus runs, temporal recheck, LT-006..009 Lean-proved — see docs/SCALE_REPORT.md,
docs/AMENDING_REPORT.md, docs/TEMPORAL_REPORT.md)._

## Status in one paragraph

Sample pipeline is complete end-to-end (Steps 1–3 + pilot): 9 core codes formalised in
Lean 4 from official e-TAR DOCX texts, references resolved against a 482,833-act TAR
index, **5 verified broken references** proved by kernel theorems (`rezultatai/errori.json`).
Pilot (remaining codes + random 100 base laws) found **0 verified errors** in the clean
current-edition subset (738 articles); its 1 candidate (IX-1565 → Energetikos 16¹) was
**retracted at hour 0** — IX-884 art. 16¹ exists live. `lake build`
passes at repo root (Lean 4.36.0, no `sorry`/`native_decide`). Reports: `docs/STEP{1,2,3}_REPORT.md`, `docs/PILOT_REPORT.md`.

## Verified findings (do not re-litigate)

| ID | Citing | Broken reference | Repealed |
|---|---|---|---|
| LT-001 | CK 2.55 | CK 2.44(3) part | 2012-04-14, XI-1953 |
| LT-002 | CK 2.58 | CK 2.44(3) part | 2012-04-14, XI-1953 |
| LT-003 | CK 3.38(5) | CK 3.21(3) article | 2017-01-01, XII-2112 |
| LT-004 | BK 81(2) | BK 94 (range 90–94 endpoint) | 2012-07-01, XI-1861 |
| LT-005 | ANK 608 | ANK 243¹(1) article | 2026-08-01, XV-732 |
| LT-006 | I-446 (Žemės) art. 64 | I-446 art. 55 | 2026-05-01, XV-704 |
| LT-007 | IX-751 (PVM) art. 88-1 | IX-751 art. 122(3) | 2008-01-01, X-1251 |
| LT-008 | IX-2206 (Užsieniečių) art. 140-8 ×2 | IX-2206 art. 140¹⁶ | 2025-01-01, XIV-816 |
| LT-009 | I-1143 (Tabako) art. 26 | I-1143 art. 16² | 2021-05-01, XIII-3378 |

LT-006..009: corpus-scale discoveries, Lean in `LtLaw/RepertiNew.lean`, generator
`scripts/gen_lean_new.py` (dedupes spurious empty duplicate headings; IX-751 has one).
LT-010..012: batch-1 temporal promotions, Lean in `LtLaw/RepertiBatch1.lean`,
generator `scripts/gen_lean_batch1.py` (see `docs/BATCH1_REPORT.md`).

Retracted earlier claim: DK art. 137 is **not** missing (HTML digit-split artefact;
exists in DOCX). All other Step-1 routing errors were parser artefacts — see STEP1_REPORT.

## Unresolved / open items

1. ~~**IX-1565 candidate (pilot)**~~ **RESOLVED 2026-12-11 (hour 0): RETRACTED.**
   Šilumos ūkio įstatymas (IX-1565) arts. 30, 34 → Energetikos įstatymo 16¹ straipsnio (×3).
   Current act is **IX-884** (`TAR.44235B485568`, in force 2002-07-01; an earlier note saying
   IX-1589 was wrong — that number is an unrelated ratification law). IX-884 current edition
   (suvestinė nuo 2026-11-01) art. 16¹ exists and is live: "16-1 straipsnis. Reguliuojamosios
   veiklos ataskaitų ir reguliavimo apskaitos sistemos patikra". Repealed I-828 never had a 16¹.
   The pilot flag was purely duplicate-title lookup. Evidence: `data/candidate_ix1565_check.json`,
   script `scripts/check_candidate_ix1565.py`.
2. **Undated placeholders:** CK 6.887–6.891, BPK 306, VVT 29 are repealed-placeholder articles
   without an ISO repeal date in heading/footnote paras we parsed. Model encodes them as
   `abrogato=true, repealDate=0` (any current reference flags broken; historical semantics unclear).
3. **Hyphen ranges** (`117-132`) may be missed (en/em/unicode-dash ranges handled;
   Word symbol-font dash U+F02D handled in DOCX reader).
4. **Provision-at-date deferred:** sample-target checks use current edition only.
   Historical editions = data.gov.lt `Suvestinė` model (`galioja_nuo/galioja_iki` + `tekstas_lt`);
   stream-and-discard per act, do not store all editions (multi-GB).
5. **Other-law provision level deferred:** external targets validated at act level only
   (23 refs in sample; expand by fetching target act DOCX when scaling).

## Reproduction (exact order)

Data dir defaults to repo root (`LT_LAW_DATA` env override). Gitignored/regenerable:
`tar_index.jsonl` (614 MB), `formats/`, `extracted_v1/`, `resolver_v1_results.json`, `.lake/`.

```powershell
# 0. Lean toolchain (Windows): use elan-init.exe from the GitHub release ZIP,
#    NOT elan-init.ps1 with `-y` (PowerShell binds -y to -Verbose and fails).
#    Then: elan toolchain install stable   (stable = leanprover/lean4:v4.36.0 here)
python scripts/fetch_current.py     # discover current edition ids (HTML -> current/)
python scripts/fetch_formats.py     # DOCX by edition id -> formats/  (ids hardcoded from Dec-2026 snapshot; refresh via fetch_current/asr if stale)
python scripts/build_tar_index.py   # ~27 min stream -> tar_index.jsonl (482,833 acts)
python scripts/extractor.py         # formats/*.docx -> extracted_v1/*.json
python scripts/resolver.py          # extracted_v1 + tar_index -> resolver_v1_results.json
python scripts/gen_lean.py          # -> LtLaw/Gen/*.lean, LtLaw/Reperti.lean, rezultatai/errori.json
lake build                          # ~4-5 min wall (Gen modules in parallel), Reperti seconds
```

Corpus scale run (2026-12-11):
```powershell
python scripts/build_manifest.py        # data/corpus_manifest.jsonl (2064 base + 10343 amending)
python scripts/fetch_corpus.py --category base       # ~5 min, 0 fail; then --category amending (~23 min)
python scripts/extract_corpus.py --category base     # --workers 4; then --category amending
python scripts/resolve_corpus.py --category base     # -> corpus_results.json; --category amending -> amending_results.json
python scripts/scale_summary.py; python scripts/amending_summary.py
python scripts/fetch_suvestine.py       # ~1h stream -> suvestine_targets.json (gitignored, 80MB)
python scripts/temporal_recheck.py      # -> data/temporal_summary.json
python scripts/gen_lean_new.py          # LT-006..009 Gen modules + RepertiNew + errori.json append
lake build                              # 38 jobs
```
Local-only corpus data (gitignored, regenerable): `corpus_docx/` (~500MB all acts),
`extracted_corpus/`, `fetch_log.jsonl`, `corpus_results.json`, `amending_results.json`,
`suvestine_targets.json`, `temporal_results.json`.

Pilot rerun: `scripts/pilot_select_fetch.py` (selection+fetch; asr edition links exist only
for multi-edition acts in static HTML — fallback is `/rs/legalact/<id>/format/MSO2010_DOCX/`),
`scripts/pilot_fetch_fallback.py`, `scripts/pilot_analyze.py` → `pilot_results.json`.

Lean quirk: imported generated constants need `decide +kernel +revert`
(plain `decide +kernel` fails with “free variables” in 4.36 for cross-module defs).

## Local-only artifacts (not in git, do not delete lightly)

Original working dir (pre-repo): `../lt-law-sample/` relative to a clone — i.e. the
operator's `lt-law-sample/` folder contains `tar_index.jsonl` (27-min rebuild),
`formats/`, `pilot/` DOCXs, `extracted_v1/`, HTML caches (`current/`, `official/`).
The GitHub repo is self-sufficient for the Lean build; the Python pipeline needs the
regenerable data above.

## Next steps (prioritized, from pilot + discussion)

0. **DONE in the 16-hour run (2026-12-11):** classifier v2 (G1–G11 fixes, tests 22/22+G10);
   full corpora fetched/extracted/resolved (base 2,064 acts/21,300 refs; amending 10,343
   acts/92,332 refs); temporal provision-at-date recheck over 14,387 candidates
   (4,192 temporal artefacts confirmed; 103 repealed-before-date + 2,964 absent-at-date
   candidates pending adjudication); LT-006..009 Lean-proved. `lake build` 38 jobs OK.

1. **Temporal candidates:** batch 1 DONE (2026-12-11, `docs/BATCH1_REPORT.md`):
   103 repealed-before-date rows → 96 groups → 3 promoted (LT-010 XII-1818→BVK 149/150,
   LT-011 XIV-635→IX-2135 63(3), LT-012 XIV-2406→VIII-450 art.11; Lean in
   `LtLaw/RepertiBatch1.lean`, `scripts/gen_lean_batch1.py`, 46-job build OK).
   Key adjudication rule learned: use citing act **adoption** date vs repeal date
   (XI-1480/XIV-785 demoted: adopted before repeal = spent instructions, not errors);
   demote same-law repealers, entry-into-force lists, unnumbered-article conventions.
   Batch 2 DONE as triage+DOCX-verify (2026-12-11, `docs/BATCH2_REPORT.md`): 2,964 rows
   triaged (1,110 survivors after adoption-date/context filters), all survivors DOCX-verified
   (830 genuine_docx) — but spot-checks (XV-258→I-2223 15-1 same-law creation, I-1001
   point-structured parts, I-2223 unnumbered-paragraph convention closed as artefact)
   show no safe promotions without per-case manual reads. Next: manual cluster reads
   (top targets I-829, XIII-1162, IX-743 in `data/batch2_verdicts.json`).
   Batch 5 DONE (2026-12-11, `docs/BATCH5_REPORT.md`): Q1 repealed pool (122 rows →
   112 groups) adjudicated, **0 promotions** (24 DOCX-artefact groups: suvestine
   whole-article placeholder bleed); temporal placeholder-part fix applied
   (repealed 122 → 65, genuine 2,894 → 2,837); I-2882 probe closed as
   unnumbered-paragraph convention (156 rows).
   Batch 6 DONE (2026-12-11, `docs/BATCH6_REPORT.md`): residual repealed rows all
   batch-5-adjudicated; Q2 re-triaged (805 survivors, 497 genuine_docx), 211 rows
   demoted by cluster (IX-743 G11, I-678 bankų/banko stemmer shadowing — fix
   deferred to lemmatizer), 286 pending.
   Resolver phrase fix DONE (2026-12-12, `docs/RESOLVER_FIX_REPORT.md`): raw-token
   overlap tie-breaker in `TarIndex.lookup` (banko/bankų discrimination works both
   ways; sample-9 A/B row-identical 1817/3). Re-resolved: base flags 820→771,
   amending 12,317→12,281, temporal genuine 2,837→2,574 (I-678 genuine 204→4).
   Batch 7 DONE (2026-12-11, `docs/BATCH7_REPORT.md`): 80 pending rows demoted
   (treaty refs ×37, parallel-ABĮ I-528 ×16 — I-528 never exceeds 51 arts in
   suvestine/DOCX; generic-draudimo ×8; IX-2538 multi-act ×6; fusions ×5);
   XII-1869 closed as DOCX artefacts. 206 pending.
   Batch 8 DONE (2026-12-12, `docs/BATCH8_REPORT.md`): post-fix re-triage
   (746 survivors, 440 genuine_docx); VIII-1835 phantom resolved — arts. 26¹/26²
   superscript headings (XI-354, 2009) missed by parser/suvestine, 12 rows demoted.
   199 genuine pending in small clusters (long tail). Promotions: 0.
   Extractor fix DONE (2026-12-12, `docs/EXTRACTOR_FIX_REPORT.md`): literal
   superscript headings (26¹ → 26-1) + asterisk parts now parse; sample-9
   row-identical; corpus re-extracted/re-resolved (flags 771→767 base,
   12,281→12,265 amending, temporal genuine 2,574→2,557).
   Suvestine fix DONE (2026-12-12, `docs/SUVESTINE_FIX_REPORT.md`): offline rename
   of 1,305 fused superscript keys in `suvestine_targets.json` (160 acts);
   temporal genuine 2,557→2,409.
   Batch 9 DONE (2026-12-12, `docs/BATCH9_REPORT.md`): 79 more demoted
   (chained ×15, G11 ×13, treaty ×10, register-shadowing ×8, parts-repr ×6…);
   120 pending ≤5-row clusters. **Workstream A closed** — tail in
   `data/batch9_verdicts.json`.
2. ~~**Resolve IX-1565 candidate**~~ **Done (hour 0): retracted** — IX-884 art. 16¹ exists live (see open items).
3. ~~**Scale run**~~ **Done:** all in-force base (2,064) + amending (10,343) acts resolved.
   Density so far: codes 5/5,184 articles; clean base subset 0/738; corpus-wide verified
   tier = LT-006..009 (repealed placeholders cited operatively in current editions).
4. ~~**Temporal layer**~~ **Done (v1):** Suvestinė editions for 639 candidate targets;
   provision-at-date recheck classification in `data/temporal_summary.json`. Remaining:
   per-row adjudication (step 1) + repealer grouping for promoted rows.
5. **Semantic tier (V2, Lexifina-style):** conflicting/circular definitions, figure-vs-list
   mismatches, conflicting deadlines — needs double-read rule extraction; not promised.
   Workstream C DONE for DK scope (2026-12-12, `docs/SEMANTIC_DK_REPORT.md`): double-read
   extraction over XII-2603 found **no verified conflicts** (53 definitions, 0 duplicates,
   7 benign cycles, deadline families consistent); consistency theorems in
   `LtLaw/SemanticDK.lean` (48-job build).
   Workstream B DONE (2026-12-12, `docs/SEMANTIC_REPORT.md`): simplemma lemmatizer +
   window/dual-mode matching (`scripts/semantic_pilot4.py`, needs `pip install simplemma`
   + Python314 interpreter): dead-definition candidates 626 → 60 (arts. 1–3: 28,
   exhaustive manual precision 79%); duplicates 14 groups/0 verified conflicts;
   deadline arithmetic +S-002 XI-1923. The 22 truly-dead aliases hand-verified
   2026-12-12: `docs/DEAD_DEFINITIONS_ANNEX.md` (0 alias uses after definition in
   all 22; 5 with forward uses before definition). Note: lemmatizer does NOT fix resolver
   banko/bankų shadowing (both lemmatize to *bankas*) — resolver needs phrase-level
   disambiguation if pursued.
6. **Bill linting demo — DONE 2026-12-12** (`docs/BILL_LINT_DEMO.md`, `scripts/bill_lint.py`):
   XVP-1818(2) DOCX from e-seimas (`/rs/legalact/TAP/<guid>/format/MSO2010_DOCX/` —
   the JSF portal's documentSearch/download needs session handling; direct DOCX
   pattern above works with cookies). 20 refs: 16 clean, 4 flags on I-2223 art. 17
   (repealed 2017-11-01) cited operatively in draft art. 3. Scale run 2026-12-12:
   +4 bills linted clean (86 refs, 0 flags) — `scripts/bill_lint.py` generalised
   with --docx/--regnr/--title/--ref-date/--guid/--out args.

## Disk budget (full scale)

Measured after full run: tar_index 614 MB + corpus DOCX ~0.5 GB (12,407 acts) +
extracted_corpus JSON + suvestine_targets.json 80 MB + `.lake` ~50 MB ≈ **1.5 GB working set**.
GitHub committed content stays ~10–20 MB (Gen sources for 13 acts). Suvestinė texts were
streamed and discarded (provision tables only) as planned.
