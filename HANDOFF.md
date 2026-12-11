# Handoff — LtLaw status, reproduction, next steps

_Last updated: 2026-12-11 (Step 3 + pilot complete, repo published; hour 0 baseline +
classifier v2 done — see docs/HOUR0_BASELINE.md, docs/CLASSIFIER_V2_REPORT.md)._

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

1. ~~**Classifier upgrades for amending laws**~~ **DONE (hours 1–4, 2026-12-11)** — see
   `docs/CLASSIFIER_V2_REPORT.md`: pilot flags 549→61 (all residual = temporal/bibliography
   classes), clean subset 10→2 (both IX-1768 bibliography G7), golden G1–G6 fixed,
   sample-9 resolver regression clean (LT-003/004/005 preserved; 2 correct routing fixes
   BPK 362/CPK 739 → BVK). Tests: `scripts/test_classify_v2.py` (19/19).
   Next: scalable fetcher for ~2,100 base acts (hours 4–6), then full base run.
2. ~~**Resolve IX-1565 candidate**~~ **Done (hour 0): retracted** — IX-884 art. 16¹ exists live (see open items).
3. **Scale run:** all in-force base/approval acts (~2,100; 12,377 Įstatymas rows incl. 9,344
   amending + 925 supplementing — amending laws are the expected richest source and become
   measurable after (1)). Pilot density so far: codes 5/5,184 articles; clean base subset 0/738.
4. **Temporal layer:** Suvestinė editions per act → provision-at-date + “broken since” dating,
   grouped by repealing act (one coordination fix per cluster).
5. **Semantic tier (V2, Lexifina-style):** conflicting/circular definitions, figure-vs-list
   mismatches, conflicting deadlines — needs double-read rule extraction; not promised.
6. **Bill linting demo:** run tiers 1–2 on a draft law (Lexifina H.R. 930 analogue).

## Disk budget (full scale)

~2–3 GB working disk for base corpus (index 614 MB + DOCX ~0.3–0.5 GB + extracted ~0.1 GB +
`.lake` oleans ~0.5–1 GB); ~3–4 GB with amending-law sources kept. GitHub committed content
stays ~10–20 MB. Stream-and-discard historical editions (never store all Suvestinė texts).
