# LtLaw — Lietuvos teisė Lean 4 forma

**English summary.** An experiment (inspired by [DVNS Law](https://github.com/dg996/dvns-law)
for Italy and [Lexifina](https://github.com/lexifina/lean-us-law) for the US):
nine core Lithuanian codes/acts are encoded in Lean 4 from the official e-TAR
consolidated texts, cross-references are checked against provision existence and
validity, and every published error is backed by a Lean kernel theorem
(`decide +kernel`, no `sorry`, no `native_decide`).

Sample scope: Civil Code, Criminal Code, Criminal Procedure Code, Civil Procedure Code,
Labour Code, Administrative Offences Code, Administrative Cases Procedure Act,
Road Transport Code, Inland Waterway Transport Code — **5,184 articles, 1,910 references**.
Result: **5 verified broken references** (references to repealed articles/parts),
each hand-verified against the official text. See `rezultatai/errori.json` and `docs/`.

## Rasti klaidų (5)

| ID | Kur | Kas negerai | Panaikinta |
|---|---|---|---|
| LT-001 | CK 2.55 → 2.44(3) | dalis panaikinta | 2012-04-14 (XI-1953) |
| LT-002 | CK 2.58 → 2.44(3) | dalis panaikinta | 2012-04-14 (XI-1953) |
| LT-003 | CK 3.38(5) → 3.21(3) | straipsnis panaikintas | 2017-01-01 (XII-2112) |
| LT-004 | BK 81(2) → 90–94 (94) | straipsnio galas panaikintas | 2012-07-01 (XI-1861) |
| LT-005 | ANK 608 → 243¹(1) | straipsnis panaikintas | 2026-08-01 (XV-732) |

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

Duomenų katalogas numatytai = repozitorijaus šaknis; galima perkelti per
`LT_LAW_DATA` aplinkos kintamąjį (scriptai rašo į `<data>/extracted_v1/`, `<data>/formats/` …).

Pilotinis mastelio bandymas (likę kodeksai + 100 atsitiktinių įstatymų): `docs/PILOT_REPORT.md`.

## Šaltiniai ir licencijos

- Teisės aktų tekstai: oficialus Teisės aktų registras (e-TAR), data.gov.lt rinkinys 2613 (CC BY 4.0).
- Kodas (Lean + Python): MIT (žr. `LICENSE`).
- Straipsnių ribojimai / žinomos spragos: `docs/STEP1_REPORT.md`, `docs/STEP2_REPORT.md`, `docs/STEP3_REPORT.md`.

## Statusas

Eksperimentas / prototipas (sample 9 aktai), ne oficialus šaltinis ir ne teisinė konsultacija.
Kitas žingsnis — mastelio didinimas į visus galiojančius bazinius įstatymus ir pakeitimo įstatymus.
