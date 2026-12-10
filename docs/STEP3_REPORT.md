# Step 3 report — Lean model (sample: 9 codes)

Toolchain: elan + **Lean 4.36.0** (stable in this environment, same pin as DVNS).
Project: `lt-law/` · Generator: `gen_lean.py` · Build: **`lake build` ✔ 28 jobs, no `sorry`/`native_decide`**.

## Model (adapted from DVNS `Model.lean`)

- Designation encoding to `Nat`: plain acts `base*100+sub` (`72¹→7201`, part `2¹→201`);
  CK `book*10^7 + article*100 + sub` (`6.228⁷→6022807`). Injective per act.
- Balanced BSTs per act: articles → parts (`Dalis`: repealDate + point tree) → points.
- Date-aware repeal: articles and parts carry `repealDate : Nat (YYYYMMDD, 0=unknown)`;
  articles also `abrogato : Bool` (placeholder present in current text).
  `esito` outcomes: ok / attoAbrogato / articoloInesistente / articoloAbrogato /
  dalisAbrogato / dalisInesistente / punktasInesistente / nonVerificabile.
  Reference date = citing act's edition start.
- `guasti` aggregate (DVNS pattern): per target act, all sample-target references
  expanded (lists/ranges expanded to members/endpoints) grouped by target.

## Theorems (`LtLaw/Reperti.lean`, 20 + 6 Testo examples)

- 9× `guasti_<act>` — complete outcome lists per target act, `decide +kernel +revert`
  (the `+revert` is needed for imported generated constants in Lean 4.36;
  plain `decide +kernel` fails with “free variables” — augments DVNS Esempi pattern).
- 5 per-error theorems; 3 positive controls (DK 137 exists, CK 6.228⁷ ok, BK 147² ok);
  3 duplicate-numbering theorems (KEL, VVT, ABTĮ — larger acts verified in Python extractor).
- `LtLaw.Testo`: date-validity (29 Feb leap/non-leap, 31 Apr), repeated words/pairs, expired term.

Build times: Gen modules built in parallel (~4 min wall), Reperti 6.5 s.

## Findings (5 verified errors, `lt-law/rezultatai/errori.json`)

| ID | Citing | Broken reference | Repealed on | Repealing law |
|---|---|---|---|---|
| LT-001 | CK 2.55 | CK 2.44(3) — part | 2012-04-14 | XI-1953 |
| LT-002 | CK 2.58 | CK 2.44(3) — part | 2012-04-14 | XI-1953 |
| LT-003 | CK 3.38(5) | CK 3.21(3) — article | 2017-01-01 | XII-2112 |
| LT-004 | BK 81(2) | BK 90–94, art. 94 endpoint | 2012-07-01 | XI-1861 |
| LT-005 | ANK 608 | ANK 243¹(1) — article | 2026-08-01 | XV-732 |

LT-001/002 are new beyond the Step-2 resolver (which checked article-level placeholders
only): CK 2.44(3) is a part-level placeholder (`3. Neteko galios nuo 2012-04-14` in DOCX,
verified paragraph-level). All 5 verified directly in official DOCX heading/part paragraphs.

## Notes / limitations

- Undated placeholders (CK 6.887–6.891, BPK 306, VVT 29): `abrogato=true, repealDate=0`.
  No sample references target them; historical-date semantics for undated repeals need care when scaling.
- Points collected from paragraph starts only (numeric points); lettered sub-points ignored.
- Provision-at-date (historical editions) still deferred — needs Suvestinė edition texts per act.
- Sample scope only (9 acts). Scaling to all in-force laws = Step 4: reuse extractor+generator
  with TAR index (12,377 in-force Įstatymas rows incl. amending laws; filter base laws first).
