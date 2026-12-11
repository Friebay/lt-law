# LtLaw — Lietuvos teisė Lean 4 forma

**English summary.** An experiment (inspired by [DVNS Law](https://github.com/dg996/dvns-law)
for Italy and [Lexifina](https://github.com/lexifina/lean-us-law) for the US):
nine core Lithuanian codes/acts are encoded in Lean 4 from the official e-TAR
consolidated texts, cross-references are checked against provision existence and
validity, and every published error is backed by a Lean kernel theorem
(`decide +kernel`, no `sorry`, no `native_decide`).

Lean scope: the 9 sample codes (5,184 articles, 1,910 references) plus 4 further acts
found by the full-corpus scale run. The Python pipeline has been run over **all in-force
Seimas laws**: 2,064 base/approval acts (26,405 articles, 21,300 references) and 10,343
amending laws (69,472 articles, 92,332 references) — see `docs/SCALE_REPORT.md`,
`docs/AMENDING_REPORT.md`, `docs/TEMPORAL_REPORT.md`.
Result: **12 verified broken references** (references to repealed articles/parts),
each hand-verified against the official text and proved in Lean. See `rezultatai/errori.json`.

## Rasti klaidų (12)

| ID | Kur | Kas negerai | Panaikinta |
|---|---|---|---|
| LT-001 | CK 2.55 → 2.44(3) | dalis panaikinta | 2012-04-14 (XI-1953) |
| LT-002 | CK 2.58 → 2.44(3) | dalis panaikinta | 2012-04-14 (XI-1953) |
| LT-003 | CK 3.38(5) → 3.21(3) | straipsnis panaikintas | 2017-01-01 (XII-2112) |
| LT-004 | BK 81(2) → 90–94 (94) | straipsnio galas panaikintas | 2012-07-01 (XI-1861) |
| LT-005 | ANK 608 → 243¹(1) | straipsnis panaikintas | 2026-08-01 (XV-732) |
| LT-006 | Žemės įst. (I-446) 64 → 55 | straipsnis panaikintas | 2026-05-01 (XV-704) |
| LT-007 | PVM įst. (IX-751) 88-1 → 122(3) | straipsnis panaikintas | 2008-01-01 (X-1251) |
| LT-008 | Užsieniečių įst. (IX-2206) 140-8 → 140¹⁶ (×2) | straipsnis panaikintas | 2025-01-01 (XIV-816) |
| LT-009 | Tabako įst. (I-1143) 26 → 16² | straipsnis panaikintas | 2021-05-01 (XIII-3378) |
| LT-010 | XII-1818 (BVK pak.) → BVK 149/150 | straipsniai panaikinti | 2010-03-01 |
| LT-011 | XIV-635 art.60 → IX-2135 63(3) | dalis neegzistuoja | — |
| LT-012 | XIV-2406 → VIII-450 11 | straipsnis panaikintas | 2023-09-01 (XIV-1732) |

Teorema įrodo teiginį apie perskaitytą tekstą; kad perskaitymas teisingas, kiekviena
klaida patikrinta oficialiame e-TAR tekste (citata + nuoroda į `rezultatai/errori.json`).

## Surinkimas (build)

Reikia [elan](https://github.com/leanprover/elan); versija fiksuota `lean-toolchain`:

```
lake build
```

## Pipeline (`scripts/`)

Kelias nuo oficialaus teksto iki teoremos — visa grandinė yra repozitorijuje:

1. `scripts/fetch_current.py` / `scripts/fetch_formats.py` — oficialios e-TAR
   galiojančių redakcijų DOCX (`formats/`, nekomituojama) + HTML atsarginis variantas.
2. `scripts/build_tar_index.py` — TAR aktų metaduomenų indeksas iš data.gov.lt
   (`tar_index.jsonl`, ~614 MB, nekomituojama; ~27 min srautinio parsisiuntimo).
3. `scripts/extractor.py` — DOCX → straipsniai/dalys/punktai JSON
   (approval-law split, annex truncation, historical redactions, superscript
   sub-articles, amendment-footnote stripping, ingestion guards).
4. `scripts/resolver.py` — nuorodų klasifikavimas ir rezoliucija (TAR indeksas,
   laikinoji akto galiojimo patikra, dalies/punkto egzistavimas).
5. `scripts/gen_lean.py` — generuoja `LtLaw/Gen/<ACT>.lean`, `LtLaw/Reperti.lean`
   ir `rezultatai/errori.json`. Generuoti failai yra komituojami (kaip DVNS Law).
6. Mastelio grandinė: `scripts/build_manifest.py` → `scripts/fetch_corpus.py` →
   `scripts/extract_corpus.py` → `scripts/resolve_corpus.py` (v2 klasifikatorius,
   `scripts/test_classify_v2.py`), temporalinis sluoksnis `scripts/fetch_suvestine.py` +
   `scripts/temporal_recheck.py`, naujų aktų Lean generavimas `scripts/gen_lean_new.py`.

Duomenų katalogas numatytai = repozitorijaus šaknis; galima perkelti per
`LT_LAW_DATA` aplinkos kintamąjį (scriptai rašo į `<data>/extracted_v1/`, `<data>/formats/` …).

Pilotinis mastelio bandymas (likę kodeksai + 100 atsitiktinių įstatymų): `docs/PILOT_REPORT.md`.
Pilna mastelio analizė: `docs/SCALE_REPORT.md`, `docs/AMENDING_REPORT.md`, `docs/TEMPORAL_REPORT.md`;
suvestinės skaičiais: `data/corpus_summary.json`, `data/amending_summary.json`, `data/temporal_summary.json`.

## Šaltiniai ir licencijos

- Teisės aktų tekstai: oficialus Teisės aktų registras (e-TAR), data.gov.lt rinkinys 2613 (CC BY 4.0).
- Kodas (Lean + Python): MIT (žr. `LICENSE`).
- Straipsnių ribojimai / žinomos spragos: `docs/STEP1_REPORT.md`, `docs/STEP2_REPORT.md`, `docs/STEP3_REPORT.md`.

## Statusas

Eksperimentas / prototipas, ne oficialus šaltinis ir ne teisinė konsultacija.
Mastelis atliktas (2 064 baziniai + 10 343 pakeitimo įstatymai); liko temporalinių
kandidatų rankinė adjudikacija ir semantinis (Lexifina stiliaus) sluoksnis — žr. `HANDOFF.md`.
