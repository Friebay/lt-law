# Bill-linting demo (Workstream D, 2026-12-12)

Run tiers 1–2 (mechanical + temporal) over a current Seimas draft bill, reusing
the corpus pipeline (`scripts/bill_lint.py`; evidence `data/bill_lint_xvp1818.json`).

**Input (official):** XVP-1818(2) — *Planuojamos ūkinės veiklos poveikio aplinkai
vertinimo įstatymo Nr. I-1495 1, 2, 3, 5, 7, 8 straipsnių, 1 ir 2 priedų pakeitimo
įstatymo projektas*, status `Registruotas`, registered 2026-11-12 (Aplinkos apsaugos
komitetas). DOCX from e-seimas:
`https://e-seimas.lrs.lt/rs/legalact/TAP/00eef630de9511f1a41b93970e21a366/format/MSO2010_DOCX/`
(fetched 2026-12-12; local cache `bill_xvp1818.docx`, gitignored).

## Result: 20 references, 16 clean, 4 flags (1 distinct stale target)

- Tier 1 (classifier v2 + TAR index + provision existence vs current corpus):
  15 refs to the amending target I-1495 resolve `prov_ok`; 1 other-law ref OK;
  **4 refs flag `prov_repealed_placeholder`**.
- Tier 2 (temporal provision-at-date vs suvestine edition at 2026-11-12):
  same 4 rows `genuine_repealed_before_date`; 15 `temporal_artefact_exists_at_date`;
  1 `no_target_table` (Mobilizacijos įstatymas not in suvestine targets).

**Flagged (draft art. 3, inserting I-1495 art. 3(8-1)/(8-2) texts):** operative
cross-references to *Aplinkos apsaugos įstatymas* (I-2223) art. 17(3), (4), (5) —
"galioja bent viena iš … 17 straipsnio 3 dalyje nurodytų sąlygų", "per … 17 straipsnio
3 dalyje nurodytą terminą" (×2), parts 4 and 5 likewise. Art. 17 was repealed
**2017-11-01** (XIII-530): current corpus text is a repealed placeholder
("Straipsnio naikinimas: Nr. XIII-530, 2017-06-27…") and the suvestine edition at
2026-11-12 agrees. A 2026 draft should point at the current home of those
screening conditions/terms (cf. XV-258 (2025) referencing I-2223 art. 15-1 in the
same role) — drafters to confirm the successor provision.

## Caveats

Demo only: tier-2 flags are candidates for human review, not verified errors in
the `errori.json` sense (no Lean theorem; the draft is not law). Tier-1 `prov_ok`
uses current corpus tables (classifier v2 contracts unchanged: 22/22+G10).
Reproduce: `python scripts/bill_lint.py` (needs `tar_index.jsonl`, corpus tables,
`suvestine_targets.json` in BASE/parent as usual).

## Scale run (2026-12-12): 4 more bills, all clean

`bill_lint.py` generalised (`--docx/--regnr/--title/--ref-date/--guid/--out`);
DOCXs from `https://e-seimas.lrs.lt/rs/legalact/TAP/<guid>/format/MSO2010_DOCX/`:

| Bill | Ref date | Articles | Refs | Flags |
|---|---|---:|---:|---:|
| XVP-2039 Rinkliavų (VIII-1725) — first variant | 2026-11-05 | 2 | 1 | 0 |
| XVP-2002 Specialiųjų žemės naudojimo sąlygų (XIII-2166) | 2026-12-09 | 6 | 6 | 0 |
| XVP-1231(2) Darbo kodekso pakeitimas (→ XII-2603 via fuzzy title; adopted as XV-1058) | 2026-06-04 | 39 | 64 | 0 |
| XVP-965(2) Klimato kaitos (XI-329; adopted as XV-919) | 2026-02-04 | 10 | 15 | 0 |

Combined with the demo bill: **106 references across 5 bills, 4 flags — all in
XVP-1818(2), all the same stale I-2223 art. 17 target.** Drafts prepared through
normal committee/ministerial channels lint clean; the stale reference in
XVP-1818(2) came from a member-tabled committee draft reusing pre-2017
screening-condition references. Evidence: `data/bill_lint_xvp{2039,2002,1231,965}.json`.
