# Step 2 report — TAR act index + citation resolver (sample: 9 codes)

## TAR act index

- Source: data.gov.lt dataset 2613, `Dokumentas` model CSV stream
  (`get.data.gov.lt/datasets/gov/lrsk/teises_aktai/Dokumentas/:format/csv`), metadata columns only.
- Built in 1,644 s: **482,833 acts**, 186,270 distinct document numbers (`atv_dok_nr`).
- Types: Įsakymas 166,481 · Sprendimas 106,347 · Nutartis 78,108 · Nutarimas 68,398 · Potvarkis 20,824 ·
  **Įstatymas 15,264** · Dekretas 12,262 · rest small.
- Validity status (`galioj_busena`): galioja 389,715 · negalioja 92,534 · neįsigaliojęs 566 · sustabdytas 18.
- In-force Įstatymas rows: **12,377** (+ Konstitucinis įstatymas 26, Kodeksas 4) — includes amending laws;
  base-law corpus for scaling is smaller (filter titles containing pakeitimo/papildymo).
- Sample-9 cross-check: all 9 found by `dokumento_id`, document numbers correct
  (CK VIII-1864, BK VIII-1968, BPK IX-785, CPK IX-743, DK XII-2603, ANK XII-1869,
  ABTĮ VIII-1029, KEL I-1628, VVT I-1534), all `galioja`, entry-into-force dates as expected.
  Note: for patvirtinimo įstatymas documents the index dates are the *approval law's* dates;
  provision-level entry dates live in the approval law's art. 2 / edition history.

## Resolver v1 (`resolver_v1.py`, results `resolver_v1_results.json`)

Reference extraction on footnote-stripped normative text from Step 1:
single + en/em/unicode-dash ranges + comma/pair lists (members expanded).
Sentence-aware target classification (fixed during Step 2):
- `šio įstatymo/kodekso` self-references win over distant `įstatymo Nr.` mentions
  (ABTĮ self-refs had been misclassified OTHERLAW; now 93 self of 100 refs after bibliography truncation)
- long enumerations carry the named act across the list (BPK→BK sub-article lists)
- EU detection incl. `pagrindų sprendimo`; generic `<name> kodekso` → other-law
  (catches Bausmių vykdymo kodeksas, not in sample)

Resolution tiers:
1. **Sample-code target:** provision exists in current edition (Step-1 sets), part exists
   (para-starts or inline sequential scan), point exists in part region;
   repealed-placeholder articles flagged separately (below).
2. **Other-law target:** TAR index lookup — document number → quoted title → fuzzy title
   (suffix tries + head noun; Lithuanian stemmer). Act-level temporal check:
   target `isigalioja`/`negalioja` vs referencing act's suvestinė edition start.
3. **EU:** classified + identified by number, not validated (57→60 refs; top: Reg. 1071/2009, 2024/590, 1072/2009, 1107/2009).
4. **Konstitucija:** article range 1–148 (5 refs: arts. 31, 106 — ok).

### Results (1,910 reference occurrences, complete index)

| Result | Count |
|---|---:|
| ok_current (sample-code provision/part/point) | 1,819 |
| eu_external | 60 |
| resolved_in_force_at_refdate (other laws) | 23 |
| ok_constitution_range | 5 |
| broken_provision_repealed_placeholder | 3 |
| unresolved_otherlaw | 0 |
| BROKEN_ACT (repealed other act) | 0 |

Resolved other-law targets (23 refs): Vaiko teisių apsaugos pagrindų įstatymas I-1234 (9),
Bausmių vykdymo kodekso patvirtinimo įstatymas IX-994 (3), Probacijos įstatymas XI-1860 (2),
Pakuočių ir pakuočių atliekų tvarkymo įstatymas IX-517 (2), Kelių priežiūros ir plėtros programos
finansavimo įstatymas VIII-2032 (2), Pensijų kaupimo įstatymas IX-1691 (1), įstatymas dėl užsieniečių
teisinės padėties IX-2206 (1), Transporto veiklos pagrindų įstatymas I-1882 (1),
Sveikatos priežiūros įstaigų įstatymas I-1367 (1), Sveikatos sistemos įstatymas I-552 (1). All in force at reference dates.

### Verified broken references (3, all repealed-placeholder provisions)

| # | Citing provision | Reference | Target status (DOCX heading) |
|---|---|---|---|
| 1 | CK art. 3.38, part 5 | `3.21 straipsnio 3 dalyje` | `3.21 straipsnis. Neteko galios nuo 2017-01-01` (XII-2112) |
| 2 | BK art. 81, part 2 | `90–94 straipsnių` (range endpoint 94) | `94 straipsnis. Neteko galios nuo 2012-07-01` (XI-1861) |
| 3 | ANK art. 608 (jurisdiction list) | `243-1 straipsnio 1 dalyje` | `243^1^ straipsnis. Neteko galios nuo 2026-08-01` (XV-732) |

All three verified directly in official DOCX heading paragraphs. No other broken
provision/part/point or act-level references in the 9-code sample.

## Limitations / deferred to Step 2b–3

- **Provision-at-date:** sample-target checks are against the *current* edition only.
  Historical provision validity needs Suvestinė editions per act (data.gov.lt `Suvestinė`
  model: `galioja_nuo`/`galioja_iki` + `tekstas_lt` — targeted fetch per act, not full stream).
  Placeholder repeal dates are parseable from heading paras (`Neteko galios nuo YYYY-MM-DD`)
  and should become provision validity ends in the Lean model.
- **Other-law provision level:** external targets validated at act level only; article/part
  existence requires fetching each target act's edition DOCX (23 refs / 10 acts in sample).
- Hyphen ranges (`117-132`) may be missed (en/em/unicode-dash ranges handled);
  approval-law transitional provisions remain excluded (V1 scope).
- Act-level dates for patvirtinimo-įstatymas documents describe the approval law;
  code-provision entry dates differ (approval law art. 2) — matters only for
  provision-at-date checks near enactment.

## Files

- Index: `tar_index.jsonl` (482,833 rows, metadata only, 614 MB on disk)
- Resolver: `resolver_v1.py`, results `resolver_v1_results.json`
- Inputs: `extracted_v1/*.json` (Step 1; classifier fixes applied in extractor + resolver)
