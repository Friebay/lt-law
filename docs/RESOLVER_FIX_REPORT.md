# Resolver phrase-disambiguation fix (2026-12-12)

Fix for the Batch-6 I-678 defect: `scripts/resolver.py` `TarIndex.lookup` now adds a
raw-token overlap bonus (+0.5 per common raw token, in both the dok_nr and fuzzy
scoring paths). Stem-identical titles (e.g. *Bankų įstatymas* vs *Lietuvos banko
įstatymas* — both stem to `{bank, įstatym}` after STOP removal) previously tied
exactly and resolved by TAR index order. The bonus stays below the −3 amending
penalty, so it cannot flip a base act to its amending act; probes confirm both
directions (`bankų įstatymo` → IX-2085, `banko įstatymo` → I-678) and that
civilinės saugos phrasing now resolves via XI-635 (chaseable) instead of IX-1225.

## Validation

- Classifier: `test_classify_v2.py` 22/22 + G10 PASS.
- Sample-9 A/B (HEAD vs fixed `resolver.py`, row-identical): 1817 ok / 3 flags,
  **0 changed rows**. (The parent directory's stale `resolver_v1_results.json`
  labels 25 rows `resolved_in_force_at_refdate` where current code emits
  `unresolved_otherlaw` in *both* versions — pre-existing label drift, not a regression.)
- Both corpora re-resolved + summaries + temporal recheck re-run:

| Metric | Before | After |
|---|---:|---:|
| Base flags (21,300 refs) | 820 | **771** |
| Amending flags (92,332 refs) | 12,317 | **12,281** |
| Temporal candidates | 12,185 | 12,101 |
| Temporal genuine total | 2,837 | **2,574** |
| genuine_absent / part_absent / repealed | 1,399 / 1,373 / 65 | 1,247 / 1,273 / 54 |
| I-678 genuine rows | 204 | **4** |

IX-2085 (the correct Bankų įstatymas) now carries 16 genuine rows (previously
misfiled under I-678) — normal backlog for future batches, not new errors.
Note: batch 5/6/7 verdict files were produced against pre-fix pools; their
per-row verdicts stand, but queue counts in those reports are superseded by
`data/temporal_summary.json` / `data/batch7_verdicts.json` successors.
