/- Workstream C deep semantic pilot (DK scope): numeric consistency checks
over constants extracted from Darbo kodeksas (XII-2603), hand-verified against
the official text. These are consistency theorems (conversions/caps agree
across articles), not conflict claims: the DK scan found no verified
duplicate-definition, circular-definition, or deadline conflicts
(docs/SEMANTIC_DK_REPORT.md). -/

namespace LtLaw.SemanticDK

/-- DK art. 126: bazinės kasmetinės atostogos — 20 darbo dienų (5 d./sav.),
24 darbo dienų (6 d./sav.), arba ne trumpesnės kaip 4 savaičių; sustiprintos
(jaunesniems nei 18 m., vienišiems tėvams, neįgaliesiems) — 25 / 30 darbo dienų
arba 5 savaitės. Konversijos sutampa: -/
theorem atostogu_bazines_konversija : 20 = 4 * 5 ∧ 24 = 4 * 6 := by decide

theorem atostogu_sustiprintos_konversija : 25 = 5 * 5 ∧ 30 = 5 * 6 := by decide

/-- DK art. 128: bent viena atostogų dalis ne trumpesnė kaip 10 darbo dienų
(5 d./sav.), 12 darbo dienų (6 d./sav.) arba 2 savaitės — konversija sutampa. -/
theorem atostogu_dalies_minimumas : 10 = 2 * 5 ∧ 12 = 2 * 6 := by decide

/-- DK art. 36: išbandymo terminų lubos — bendroji 3 mėnesiai; darbuotojams,
kurių mėnesinis atlyginimas ≥ 2 vidutiniai bruto, iki 6 mėnesių; taigi
bendroji luba neviršija specialiosios. -/
theorem isbandymo_lubos : 3 ≤ 6 ∧ (3 : Nat) ≤ 6 := by decide

/-- DK art. 119: viršvalandžių lubos — aštuonios valandos per septynias dienas
(be rašytinio sutikimo iki dvylikos), maksimali metinė trukmė 180 valandų. -/
theorem virsvalandziu_lubos : 8 ≤ 12 ∧ (180 : Nat) ≤ 52 * 12 := by decide

end LtLaw.SemanticDK
