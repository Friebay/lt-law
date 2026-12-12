# Continuation plan — LtLaw (start here in a new chat)

_Last updated: 2026-12-11. Repo: https://github.com/Friebay/lt-law (public, MIT).
This file is the entry point: read it fully, then `HANDOFF.md`, then the topic report
named in whichever workstream you pick below._

## 1. What this project is

Formalise Lithuanian law in Lean 4 (modelled on DVNS Law for Italy and Lexifina for
the US), run mechanical + temporal + semantic checks over the official e-TAR corpus,
and publish only hand-verified errors, each backed by a Lean kernel theorem
(`decide +kernel +revert`, no `sorry`, no `native_decide`).

Epistemic model (same as DVNS): Lean proves the claim over extracted provision trees;
hand-verification against the official e-TAR text bridges extraction fidelity.
Every published error needs: exact quote from official text, repeal date + repealing
act, e-TAR links, Lean theorem name — see `rezultatai/errori.json` (12 entries LT-001…012).

## 2. Current state (verified 2026-12-11)

- Lean: `lake build` **46 jobs OK** (Lean 4.36.0 via elan). 13 acts modelled
  (9 sample codes + I-446, IX-751, IX-2206, I-1143 + batch-1 IX-994, IX-2135, VIII-450).
  Theorems: `LtLaw/Reperti.lean` (LT-001…005), `LtLaw/RepertiNew.lean` (LT-006…009),
  `LtLaw/RepertiBatch1.lean` (LT-010…012 + XV-155 occurrence theorem).
- Python pipeline classifier v2 (`scripts/test_classify_v2.py` 22/22 + G10 must pass;
  sample-9 resolver regression must stay 1817 ok / 25 resolved / 3 flags / 1910 refs).
- Full corpora resolved (post-fix counts): base 2,064 acts / 26,405 articles /
  21,308 refs / 767 raw flags; amending 10,343 acts / 69,473 articles / 92,332 refs /
  12,265 raw flags. Temporal recheck over 12,083 candidates: 4,451 temporal artefacts,
  3,492 decimal artefacts, **2,409 genuine candidates** (995 absent + 1,357 part-absent
  + 57 repealed-before-date incl. already-promoted rows; batch-5 placeholder-part fix +
  resolver phrase fix + extractor & suvestine superscript fixes, see
  `docs/RESOLVER_FIX_REPORT.md`, `docs/EXTRACTOR_FIX_REPORT.md`, `docs/SUVESTINE_FIX_REPORT.md`).
- Semantic pilot: 626 dead-definition candidates (~40–50% precision, stemmer-limited),
  1 verified impossible date (XI-1924, in `docs/SEMANTIC_REPORT.md`, not in errori.json).

## 3. Local data (gitignored — do not delete; regenerable per §6)

Working dir on this machine: `C:\Users\zabit\AppData\Local\Temp\opencode\lt-law-sample\`
(repo at `…\lt-law-repo\`, data also there or in parent — scripts search BASE then parent).
Key local artifacts: `tar_index.jsonl` (614 MB), `corpus_docx/` (12,407 DOCX),
`extracted_corpus/`, `extracted_v1/`, `formats/`, `pilot/`, `suvestine_targets.json` (80 MB),
`batch1_docx/` (edition DOCX cache), `corpus_results.json`, `amending_results.json`,
`temporal_results.json`. Committed evidence: `data/corpus_summary.json`,
`data/amending_summary.json`, `data/temporal_summary.json`, `data/batch1_verdicts.json`,
`data/batch2_triage.json`, `data/batch2_verdicts.json`, `data/semantic_pilot*.json`,
`data/corpus_manifest.jsonl`, `data/candidate_targets.json`.

Toolchain quirks: use `elan-init.exe` ZIP on Windows (not `elan-init.ps1 -y`);
`lake build` needs `$env:USERPROFILE\.elan\bin` on PATH. Lean cross-module theorems
need `decide +kernel +revert`.

## 4. Workstreams (pick one; in recommended order)

### A. Temporal adjudication, batch 5 DONE 2026-12-11 (0 promotions; next: batch 6)

Batch 5 (`docs/BATCH5_REPORT.md`): Q1 122 repealed rows → 112 groups adjudicated
(24 DOCX-artefact, 21 entry-list, 21 repealer, 15 spent, 9 bibliography, …);
temporal placeholder-part fix (repealed 122 → 65, genuine 2,894 → 2,837);
I-2882 probe closed as unnumbered-paragraph convention (156 rows).
Batch 6 DONE (`docs/BATCH6_REPORT.md`): residual repealed = 0 unadjudicated;
Q2 re-triage 2,772 → 805 survivors → 497 genuine_docx; 211 manually demoted by
cluster (IX-743 G11 ×51, I-678 bankų-shadowing ×37 — stemmer defect documented,
fix deferred to lemmatizer), 286 pending. Batch 7 DONE (`docs/BATCH7_REPORT.md`):
80 more demoted (treaty-article refs ×37, parallel-ABĮ I-528 ×16, generic-draudimo
×8, multi-act IX-2538 ×6, …); XII-1869 closed as DOCX artefacts; 206 pending
(VIII-1835 arts. 26-1/26-2 phantom question first). Promotions still 0 (LT-013+ open).

### A6. Temporal adjudication, batch 8 DONE 2026-12-12 (`docs/BATCH8_REPORT.md`)

Post-fix re-triage 2,520 → 746 survivors → 440 genuine_docx; 241 demoted (incl.
VIII-1835 superscript-numbering artefact ×12 — 26¹/26² headings missed by
parser/suvestine). 199 genuine pending in small clusters (top ×8) =
`data/batch8_verdicts.json`. Batch 9 DONE (`docs/BATCH9_REPORT.md`): 79 more
demoted (chained-amending ×15, G11 ×13, treaty ×10, register-shadowing ×8, …);
120 pending in ≤5-row clusters (heading/parts representation). **Workstream A
closed here** — tail in `data/batch9_verdicts.json`. B, C (DK scope), D also done.
Method (proven in batches 1–8, reports in `docs/BATCH{1,2,3,4,5,6,7,8}_REPORT.md`):
1. Group rows by (citing act × target provision); rank by target volume.
2. For each group: read citing sentence in official extracted text; check target
   article status in the edition DOCX valid at **adoption** date (fetch via
   `suvestines_id` actualedition URL from `suvestine_targets.json`:
   `https://e-tar.lt/rs/actualedition/{dokumento_id}/{suvestines_id}/format/MSO2010_DOCX/`).
3. Promote ONLY if all hold: (a) adoption date ≥ repeal/absence (not spent instructions —
   XI-1480 and XIV-785 were demoted on exactly this), (b) operative context (not repealer /
   entry-into-force list / bibliography title / unnumbered-paragraph ordinal refs),
   (c) correct target act (not shadowing implementation/amending acts), (d) not same-law
   created/sequential.
4. Promote via `scripts/gen_lean_batch1.py` pattern (new LT-013+): Gen module if needed,
   theorems, `errori.json` entry with quote + repeal law (extract from target DOCX segment:
   heading para “Neteko galios nuo …” + following `Nr.` entry — pick latest Nr. date ≤ repeal date).
5. Demote with reason codes into `docs/BATCH9_REPORT.md`; commit per ~10 findings.

Pitfalls learned (all documented in batch reports): chained amendments (chase to ultimate
base target — implemented), multi-target amending laws (single-target assumption fails —
X-273 class), G11 decimal fusions (`2.83` = point 2 + art. 83; temporal filter fooled by
spurious dot-keys in CPK editions), unnumbered-paragraph ordinal refs (I-2223 class),
point-structured articles (I-1001 class), hyphenated-article same-law creation (XV-258 class),
suvestine whole-article placeholder bleed from a repealed part 1 (batch-5: part-listed
placeholder rows now skipped in `temporal_recheck.py`; `parts=[]` acts like I-2882 are
unnumbered-paragraph structured).

### B. Semantic tier hardening — DONE 2026-12-12 (`docs/SEMANTIC_REPORT.md` §Workstream B)

simplemma LT lemmatizer + window/dual-mode matching (`scripts/semantic_pilot4.py`):
dead candidates 626 → 60 (arts. 1–3 subset: 28, exhaustive manual precision 22/28 = 79%,
just under the 80% publish target — counts published as candidates with measured
precision); sentence-aligned duplicates: 14 groups, 0 verified conflicts;
deadline arithmetic: +1 verified impossible date S-002 XI-1923 (Kėdainių LEZ).
The 22 truly-dead arts. 1–3 aliases were hand-verified 2026-12-12 and published
in `docs/DEAD_DEFINITIONS_ANNEX.md`.

1. Replace stemmer with lemmatizer-grade LT morphology (or e-Kalba lemmas) in
   `scripts/semantic_pilot2.py` usage matching; re-measure dead-definition precision
   on a fresh manual sample (target >80% before publishing counts).
2. Restrict dead-definition claims to definitions-article terms (arts. 1–3).
3. Proper duplicate-definition check (sentence-aligned definitional sentences).
4. Deadline arithmetic in final provisions (entry dates vs adoption — XI-1924 pattern).

### C. Lexifina-style deep semantic pilot (scoped) — DONE (DK scope, negative result)

DK double-read (`docs/SEMANTIC_DK_REPORT.md`): 53 definitions, 0 duplicate-definition
conflicts, 7 benign cycle pairs, deadline families consistent; consistency theorems
in `LtLaw/SemanticDK.lean` (48-job build). No conflicts found to prove.

Pick 1–2 codes (e.g. DK or ANK): double-read extraction (LLM + human, or two passes)
of definitions/obligations/deadlines into Lean structures; prove 2–3 conflicts.
Only after A/B precision is known. Do NOT attempt all acts.

### D. Bill-linting demo — DONE 2026-12-12 (`docs/BILL_LINT_DEMO.md`)

XVP-1818(2) linted (`scripts/bill_lint.py`): 20 refs, 16 clean, 4 tier-1+tier-2 flags
— draft cites I-2223 art. 17(3)–(5), repealed 2017-11-01 (XIII-530). Scale run
(2026-12-12): +4 bills (XVP-2039/2002/1231(2)/965(2)), 86 refs, 0 flags —
106 refs/5 bills, flags only in XVP-1818(2).

Run tiers 1–2 (mechanical + temporal) on a current Seimas draft bill PDF/DOCX:
fetch from Seimas teisės aktų projektų registras, extract with corpus extractor,
resolve against corpus. Public-facing artifact; no new verified errors expected.

## 5. Hard rules

- Never publish a candidate as an error without hand-verification on official text.
- Never break the regression contracts: classifier tests 22/22+G10, sample-9 resolver
  counts (1817/25/3), `lake build` green before every push.
- Commit + push at each batch boundary (docs + data summaries committed; big local
  data stays gitignored). Reports must cite generated JSON numbers, not hand transcription.
- e-TAR fetching: polite (≤4 workers, retries with backoff); scripts already do this.

## 6. Reproduction (full pipeline, in order)

```powershell
# Lean toolchain (Windows): elan-init.exe ZIP, then: elan toolchain install stable
python scripts/build_tar_index.py     # tar_index.jsonl (~27 min; skip if present)
python scripts/build_manifest.py      # data/corpus_manifest.jsonl
python scripts/fetch_corpus.py --category base        # ~5 min; then --category amending (~23 min)
python scripts/extract_corpus.py --category base      # --workers 4; then --category amending
python scripts/resolve_corpus.py --category base      # -> corpus_results.json
python scripts/resolve_corpus.py --category amending  # -> amending_results.json
python scripts/scale_summary.py; python scripts/amending_summary.py
python scripts/fetch_suvestine.py     # ~1h stream -> suvestine_targets.json
python scripts/temporal_recheck.py    # -> data/temporal_summary.json
python scripts/gen_lean.py            # sample-9 Gen + Reperti + errori LT-001..005
python scripts/gen_lean_new.py        # LT-006..009 (append-only, idempotent)
python scripts/gen_lean_batch1.py     # LT-010..012
lake build                            # 46 jobs
```

Sample/pilot history: `docs/STEP1_REPORT.md` … `docs/STEP3_REPORT.md`, `docs/PILOT_REPORT.md`,
`docs/HOUR0_BASELINE.md`, `docs/CLASSIFIER_V2_REPORT.md`. Disk: ~1.5 GB working set local;
committed repo content ~15 MB.
