# Amending-law run report (hours 6–9 partial, 2026-12-11)

Numbers: `scripts/amending_summary.py` → `data/amending_summary.json`.

## Fetched & resolved

- In-force amending/supplementing laws in TAR index: **10,343** — fetched **10,343/10,343, 0 failures**
  (~23 min at ~450/min). Extracted: **69,472 articles**, 0 parse failures.
- References resolved with target-context classifier: **92,332** occurrences.
  - `resolved_target_in_force` (act-level): 69,592 (75%)
  - `ok_self` 11,069 · `resolved_otherlaw_in_force` 5,520 · `ok_sample9` 1,907 · EU 2,206 · Konst. 130
  - `amending_target_unresolved`: 847 refs in **61 acts** (old `Dėl … įstatymo "…"` title forms)
  - `BROKEN_TARGET_repealed`: 59 · `target_not_yet_in_force`: 852 (mostly companion-act dating)

## Provision-level flags vs CURRENT target edition: ~14k rows — temporal, not density

`targetprov_missing` 9,294 + `part_missing` 3,712 + `part_repealed` 757 + `repealed_placeholder` 350
(+ sample9-provision variants 405) are checked against the target's **current** edition.
Amending laws from 1990–2025 citing provisions since renumbered/repealed dominate this class
(e.g. I-1432 (1995) vs today's Teismų įstatymas). **Publishing these as errors would be wrong.**

The genuine subset = citations that did not exist **at the amending law's adoption date**
either. That recheck is the temporal layer now running: `scripts/fetch_suvestine.py`
streams the data.gov.lt `Suvestine` CSV (per-edition texts with `galioja_nuo/galioja_iki`),
keeping provision tables for the **639 distinct candidate target acts** (16,249 candidate rows),
then `scripts/temporal_recheck.py` will classify each candidate:
exists-at-date (temporal artefact) / absent-at-date (genuine) / repealed-before-date (genuine,
with broken-since date + repealing edition), grouped by repealing act.

## Classifier residuals at scale (new golden cases)

- **G11 decimal-point artefacts**: numbered instruction points followed by article numbers
  (`2.56 straipsnio`, `5.77 straipsnio`) parse as decimal article keys. Affects CK-style
  decimal acts' amending laws most; filter: decimal keys only valid when target act uses
  decimal numbering (corpus article-set check does this implicitly at provision level).
- Title-internal refs (`…įstatymo 1, 3, 4… straipsnių pakeitimo… įstatymo 32 straipsnio 3 dalyje`)
  — operative ref is to the amending law's article; title-internal numbers inherit its target.

## Temporal recheck (completed)

Provision-at-date recheck ran over all candidate rows (see `docs/TEMPORAL_REPORT.md`):
4,192 temporal artefacts confirmed (existed at citing date), 3,434 decimal artefacts,
2,964 genuine-absent candidates + 103 repealed-before-date candidates pending
adjudication (wrong-target, same-law creation and extraction misses sampled inside them).
Final amending counts after lookup/classifier fixes: 92,332 refs, 70,609 target-resolved
act-level, `amending_target_unresolved` down to 74 refs / 17 acts. Unresolved-otherlaw
89 refs (degenerate single-stem attempts no longer counted as resolved).

## Status

Base corpus: see `docs/SCALE_REPORT.md` (LT-006…009 verified + Lean-proved).
Amending candidates are a research backlog tier, not published errors.
