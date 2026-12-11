# Pilot report — remaining codes + random 100 base laws (30-min pilot)

## Fetched & parsed
- Remaining codes from TAR index scan: Polit​ikų elgesio kodeksas X-816, Geležinkelių transporto
  kodeksas IX-2152, Bausmių vykdymo kodeksas IX-994, + Rinkimų kodeksas XIV-1381 (konstitucinis
  įstatymas — missed by rusis filter, fetched separately), + 2 non-Seimas codes via legalact fallback
  (Visuomenės informavimo etikos, ISPS) and ANK tvarkos įstatymas XIII-153 — 7 code files.
- Random 100 in-force base laws (seed 42, from 2,454-law pool; ~2,100 base+approval acts in force total).
- Total pilot DOCX: **107 files, 1,357 articles parsed**. Sources: 26 actualedition (current
  consolidated) + 81 legalact fallback (single-edition/original — portal exposes edition links
  in static HTML only for multi-edition acts). `pilot_results.json` has per-act source labels.

## Results (adjudicated)

All-pilot aggregate is dominated by artefacts (see below). Credible subset =
current-edition, non-amending acts **excluding** 4 amending-title acts that slipped the
title filter (XII-2607, XIII-3349, XIV-767) and 1 transitional act (IX-1162):
**22 acts, 738 articles, ~600 refs → 0 verified broken references.**

Remaining-code results: Bausmių vykdymo (100 art), Rinkimų (197 art), Politikų elgesio (10 art) —
**0 flags**. Geležinkelių transporto (103 art) — 2 flags, both classifier artefacts
(`Kodekso` self-reference misread as other-law; Elektroninių ryšių įstatymas list carry-over).

Other flags in clean subset, all adjudicated artefacts except one candidate family:
- IX-110 `self_part_repealed:6` — actually Valstybinio socialinio draudimo įstatymo art. 6
  (unknown-law list carry-over → self fallback).
- IX-1162 (transitional, 2003 edition) — refs to Bausmių vykdymo kodekso articles
  misclassified self; temporal artefacts vs later BVK amendments.
- XII-828 — refs to Sutarties dėl ES veikimo art. 140 misclassified self.
- ~~**Candidate (unresolved): IX-1565 Šilumos ūkio įstatymas arts. 30, 34 → Energetikos įstatymo
  16¹ straipsnio (×3).**~~ **RESOLVED (hour 0, 2026-12-11): RETRACTED.** Current Energetikos
  įstatymas is IX-884 (`TAR.44235B485568`), not IX-1589 (unrelated ratification law — earlier
  note erred). IX-884 art. 16¹ exists live in the current edition (suvestinė nuo 2026-11-01);
  I-828 never had 16¹. Flag was duplicate-title lookup only. See `../data/candidate_ix1565_check.json`.

Dates: 339 month-day dates in pilot normative texts, **0 impossible**.
Repeated words not re-run in pilot (sample codes: 0 genuine).

## Why raw pilot flags (346 self_missing etc.) are not density

1. **Amending-law contamination:** several sampled acts are amending laws whose bare
   article numbers refer to the *target* act (named in their title), classified as self.
   Amending laws need target-act context in the classifier before they can be validated —
   they are also the richest future source (every amendment cites target provisions).
2. **Unknown named laws in lists:** list carry-over only works for indicator-listed acts;
   lists under unlisted laws (Elektroninių ryšių, Valstybinio socialinio draudimo) fall back to self.
3. **Temporal artefacts:** legalact-original acts (2003 transitional laws etc.) reference
   provisions as numbered then; later renumbering (e.g. BK) makes them look missing now.
4. **Duplicate titles:** Energetikos įstatymas I-828 (repealed predecessor, 1995–2002) vs
   IX-884 (current, since 2002-07-01) — lookup must prefer the act in force at the reference date.

## Density conclusion

- Codes (sample9 + pilot codes): 5 verified errors / 5,594 articles (9 codes: 5/5,184;
  pilot codes: 0 verified / 410 articles).
- Clean current-edition base laws in pilot: **0 verified errors in 738 articles**,
  1 candidate family (IX-1565 → Energetikos 16¹ ×3) — **retracted at hour 0** (IX-884 art. 16¹ live).
- Ordinary/amending laws are where DVNS-style density is expected, but measuring it needs
  classifier upgrades (amending-law target context, unknown-law list carry-over,
  duplicate-title temporal disambiguation) — est. half a day, then full-scale run is mechanical.

Files: `pilot/` (DOCX), `pilot_selection.json`, `pilot_results.json`, `pilot_analyze.py`, `pilot_out.txt`.
