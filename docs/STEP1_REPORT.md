# Step 1 report — format adjudication + extractor v1 (sample: 9 codes)

Date of snapshot: e-TAR current editions, `suvestinė redakcija` Jul–Dec 2026 (per act, see guards in JSON).
Source format chosen: **official DOCX** (`e-tar.lt/rs/actualedition/<id>/<edition>/format/MSO2010_DOCX/`).
Code: `extractor_v1.py` · Output: `extracted_v1/<ACT>.json`, `extracted_v1/validation.json` · Checks: `step1_checks.py`

## Format adjudication: DOCX wins over HTML (PDF not needed)

DOCX preserves what HTML destroys:
- **Superscript runs are explicit** (`w:vertAlign/superscript`): `199^1^`, `9^(1)^`, `6.228^7^`, `267^(1)^` headings parse run-aware to keys `199-1`, `9-1`, `6.228-7`, `267-1`.
- **Paragraph = heading/part** structure is clean; HTML digit-splitting (`137` → `1 37 straipsnis`) and span-split headings disappear.
- **En-dash ranges** may be `w:sym` symbol runs (BK `90–94` appeared as `9094` until sym runs were read) — now handled.
PDFs for BK/BPK were fetched as backup but not parsed: DOCX evidence was decisive and PDF text extraction would flatten superscripts worse.

## Corrections to earlier (HTML-pass) claims — retracted

| Earlier claim | DOCX adjudication |
|---|---|
| DK art. 137 referenced but missing ("verified") | **False positive. Art. 137 exists**: heading para `137 straipsnis. Nemokamos atostogos ir nemokamas laisvas laikas`. HTML heading was digit-split (`1 37 straipsnis`), so the HTML parser lost the whole article. |
| BPK → BK `9¹, 147², 199², 253², 260¹, 266¹, 267², 276⁴` unresolved/broken candidates | **All valid BK references** in long enumerations (`…baudžiamojo kodekso 93…, 147…, 147¹…, 147²…, 226…`). BK headings exist in DOCX (e.g. `147^2^ straipsnis. Naudojimasis asmens priverstiniu darbu…`). Classifier bug was a regex footnote-stripper eating the named-act indicator; fixed by paragraph-level footnote stripping. |
| ANK duplicate headings 53/256 | TAR embeds **historical redactions** inline (`53 straipsnio redakcija nuo 2023…: 53 straipsnis.…`). Excluded as historical (4 blocks); current articles unique. |
| BK `9094 straipsnių` | Range `90–94` with en-dash as DOCX symbol run; now parsed as range. |

## Extractor v1 (guards + normalization)

Guards (fail-closed, per issue #2 adapted + official cross-checks), all 9 acts **pass**:
zip/para sanity · `Suvestinė redakcija` marker · no LT/EN model-commentary phrases ·
≥10 article headings · no duplicate article keys after historical-redaction exclusion.

Normalization: approval-law split at `PATVIRTINTAS`, annex (`PRIEDAS`) truncation,
historical-redaction exclusion, superscript sub-articles (run-aware, incl. `(1)` form),
spacing variants (`6. 228`, `straipsnis .`, `1 .` parts), repealed placeholders
(`…straipsnis Neteko galios…` kept as key with `repealed_placeholder=true`),
paragraph-level amendment-footnote stripping, sentence-aware target classification
with list carry-over (named act governs whole enumeration; abbreviations CK/BK/BPK/…).

## Validation results (normative code text only; approval law, footnotes, annex excluded)

| Act | Articles | Refs extracted | With part | Broken | Part-bad |
|---|---:|---:|---:|---:|---:|
| CK | 2,013 | 277 | 144 | 0 | 0 |
| BK | 406 | 78 | 32 | 0 | 0 |
| BPK | 499 | 308 | 181 | 0 | 0 |
| CPK | 873 | 258 | 172 | 0 | 0 |
| DK | 257 | 55 | 41 | 0 | 0 |
| ANK | 791 | 752 | 315 | 0 | 0 |
| ABTĮ | 191 | 150 | 76 | 0 | 0 |
| KEL | 71 | 69 | 63 | 0 | 0 |
| VVT | 83 | 13 | 8 | 0 | 0 |
| **Total** | **5,184** | **1,960** | **1,032** | **0** | **0** |

- Lists: 219 lists, **1,277 members checked, 0 broken**.
- Dates: 71 month-day dates in normative text, **0 impossible**.
- Repeated words: **0 genuine** (whitespace-adjacent, heading-title zone excluded).
- Numbering gaps (repealed articles, informational): CK book 1: `1.101`; BPK `407–417`;
  DK `85–88`; ABTĮ `123`. DK 137 is **not** a gap in DOCX.
- Refs to other laws / EU / Constitution are classified and counted (e.g. ABTĮ: 78 other-law
  refs of 150) but not yet validated — needs the full TAR act index (Step 2).

## Interpretation

The 9 major codes are clean on mechanical/structural checks. That does **not** mean
Lithuanian law is clean — DVNS found most errors in ordinary laws and in references
broken over time by later repeals. Step 2 (act index + temporal resolution) is what
turns "exists now" into "existed and was in force on the referencing date", and
scaling beyond codes is where broken references are expected to appear.

## Known limitations carried to Step 2

1. Point-level (`punktas`/`papunktis`) references not yet validated.
2. Hyphen ranges (`117-132`) may be missed (en-dash ranges handled; singular-genitive
   hyphen forms are inserted articles, not ranges).
3. Repealed placeholders count as existing keys today; Step 2 must classify references
   to them as broken-at-date.
4. Approval-law transitional provisions excluded from validation (intentional V1).
5. Other-law/EU/Constitution targets unvalidated until the TAR act index exists.
