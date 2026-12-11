import LtLaw.Model
import LtLaw.Gen.CPK
import LtLaw.Gen.ANK
import LtLaw.Gen.IX751
import LtLaw.Gen.IX994
import LtLaw.Gen.IX2135
import LtLaw.Gen.VIII450

namespace LtLaw.RepertiBatch1
open LtLaw LtLaw.Gen

/-- XII-1818 -> BVK 149 (2015 edition: placeholder repealed 2010-03-01) -/
theorem xii1818_i_bvk149_inesistente : esito atoIX994 ⟨1, 14900, 0, 0, 20150623⟩ = .articoloInesistente := by decide +kernel +revert

/-- XII-1818 -> BVK 150 -/
theorem xii1818_i_bvk150_inesistente : esito atoIX994 ⟨1, 15000, 0, 0, 20150623⟩ = .articoloInesistente := by decide +kernel +revert

/-- XIV-635 art.60 -> IX-2135 63(3) -/
theorem xiv635_60_i_63p3_inesistente : esito atoIX2135 ⟨1, 6300, 300, 0, 20211111⟩ = .dalisInesistente := by decide +kernel +revert

/-- XIV-2406 -> VIII-450 11 -/
theorem xiv2406_i_viii450_11_abrogato : esito atoVIII450 ⟨1, 1100, 0, 0, 20231219⟩ = .articoloAbrogato := by decide +kernel +revert

/-- XV-155 art.25 -> PVM 122(3) (LT-007 occurrence) -/
theorem xv155_25_i_pvm122_abrogato : esito atoIX751 ⟨1, 12200, 300, 0, 20250410⟩ = .articoloAbrogato := by decide +kernel +revert

end LtLaw.RepertiBatch1
