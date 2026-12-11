# Semantic tier pilot (2026-12-11)

Deterministic Lexifina-style checks over the 2,064-act base corpus
(`scripts/semantic_pilot.py`, `scripts/semantic_pilot2.py`;
`data/semantic_pilot.json`, `data/semantic_pilot2.json`). No LLM involved.

## Results

| Check | Candidates | Assessment |
|---|---:|---|
| Dead definitions `(toliau – TERM)` never used again (stemmed matching) | **626** / 4,010 definitions | ~40–50% precision (sampled) — see below |
| Forward abbreviation use before definition | 7 | mostly false positives (regulation-citation conventions: `(ES)`, `KN`, `ISO` codes used before any local definition) |
| Duplicate-definition conflicts (same term, differing snippets) | 16 groups | mostly false positives (related-term definition lists in Pelno mokesčio įstatymas IX-675 etc.) |
| Impossible act dates (`isigalioja < priimtas`) | **1 verified** | XI-1924 Panevėžio LEZ: adopted 2012-03-13 (TAR), art. 13 text “įsigalioja 2012 m. sausio 1 d.” — entry into force precedes adoption in the official text |

## Dead-definition precision (manual sample of 10, seed 3)

Truly dead (term stem occurs only at definition): I-1343 `draudžiamieji`,
I-1246 `valstybė narė`, I-1113 `prekybos atstovybė` (2 hits = definition only),
I-1491 `trumpoji maisto tiekimo grandinė` (variant forms only).
False positives: stemmer mismatch on inflected forms (`informacija`/`informaciją`,
`judėjimo dokumentas` loose hits 87, `kiti dokumentai` loose 35) and shortened-use
forms. Diacritic folding (ą→a…) changed 629 → 626 only; a lemmatizer-grade stemmer
is the limiting factor, not the matching logic.

Top dead terms are mostly *reference* definitions (other acts named by short title:
`Civilinis kodeksas` ×7, `Mokslo ir studijų įstatymas` ×7, `valstybė narė` ×12,
`bazinė pensija` ×12) — plausibly genuinely unused after consolidation amendments
removed the operative articles that used them, but each needs a read before claiming.

## Verified semantic finding (S-001)

**XI-1924 (Panevėžio laisvosios ekonominės zonos įstatymas):** TAR metadata
`priimtas=2012-03-13`, `isigalioja=2012-01-01`; official text art. 13:
“Šis įstatymas, išskyrus 12 straipsnį, įsigalioja 2012 m. sausio 1 d.”
Entry into force predates adoption by ~2.5 months (retroactive establishment).
Kept out of `rezultatai/errori.json` (broken-reference schema); recorded here.

## Next steps for the tier

1. Lemmatizer-grade LT stemming (or e-Kalba morphology) → re-run dead-definition
   precision sample; target >80% before publishing counts.
2. Restrict to definitions-article terms (arts. 1–3) where dead definitions cluster.
3. Conflicting-definition check done properly: same term defined in *different*
   articles of the same act with overlapping definitional sentences (needs sentence
   alignment, not snippet-after-`)`).
4. Deadline arithmetic (DVNS-style): day-count vs date computations in final provisions.

## Workstream B hardening (2026-12-12) — `scripts/semantic_pilot3.py`, `scripts/semantic_pilot4.py`

Lemmatizer: `simplemma` LT dictionary (365k forms), pip-installed; run with that
interpreter. Iterations measured by manual adjudication (seeded samples, head-token
context evidence printed by `scripts/semantic_sample.py`):

| Matcher | Dead (all) | Dead arts. 1–3 | Manual precision |
|---|---:|---:|---|
| v2 stemmer (baseline) | 626 | — | ~40–50% (n=10) |
| v3 lemma-seq | 165 | 79 | 20/30 = 67% (both pools) |
| v4 lemma keys + window + disjunctive aliases | 102 | 46 | — |
| v4 + iterative tail-strip keys | 93 | 40 | 22/30 = 73% (seed-7 sample) |
| v4 + surface-tailstrip dual mode (final) | **60** | **28** | **dead123 exhaustive: 22/28 = 79%** |

Failure classes fixed across iterations: disjunctive aliases ("VTEK arba Komisija"
used as bare VTEK), non-contiguous uses (inserted clauses), adjective-gender lemma
splits, simplemma dictionary ambiguity (`uosto`→verb *uostyti*, `mažoms`→comparative
*mažesnis*) via dual lemma/surface modes. Remaining false positives are mostly
shortened/variant uses (alias concept reused in altered form) and a few residual
window misses. **Target >80% not quite met** (79% exhaustive dead123, borderline
calls ±2; dead-all pool ~73%): dead counts are published as *candidates with measured
precision*, not verified findings. Defs in arts. 1–3: 1,729 of 4,010 definitions.

Duplicate definitions (sentence-aligned): 14 groups; manual read: ≥12 are parallel
restatements (IX-675 merger-type definitions) or grouping artefacts — **no verified
conflict**. Forward uses: 7 (same ES/ISO-code false positives as v2).

Deadline arithmetic: entry-before-adoption scan over base corpus (entry dates in
text vs manifest `priimtas`) finds exactly 2 candidates, both hand-verified:
S-001 XI-1924 (previous section) and **S-002 XI-1923 (Kėdainių LEZ)**: adopted
2012-03-13, text art. 13 "įsigalioja 2012 m. sausio 1 d." (TAR metadata
`isigalioja=2012-03-17` disagrees with its own text). Same handling as S-001:
recorded here, not in `errori.json`.
