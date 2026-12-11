import LtLaw.Model
import LtLaw.Gen.I446
import LtLaw.Gen.IX751
import LtLaw.Gen.IX2206
import LtLaw.Gen.I1143

namespace LtLaw.RepertiNew
open LtLaw LtLaw.Gen

theorem guasti_i446 : guasti atoI446 [⟨1, 5500, 0, 0, 20260801⟩, ⟨2, 5900, 0, 0, 20260801⟩] = [(1, .articoloAbrogato)] := by decide +kernel +revert

/-- I-446 art. 64 -> I-446 art. 55: tikslas panaikintas. -/
theorem i446_64_i_55_abrogato : esito atoI446 ⟨1, 5500, 0, 0, 20260801⟩ = .articoloAbrogato := by decide +kernel +revert

theorem i446_64_i_59_ok : esito atoI446 ⟨2, 5900, 0, 0, 20260801⟩ = .ok := by decide +kernel +revert

theorem guasti_ix751 : guasti atoIX751 [⟨1, 12200, 300, 0, 20260701⟩, ⟨2, 4900, 100, 0, 20260701⟩] = [(1, .articoloAbrogato)] := by decide +kernel +revert

/-- IX-751 art. 88-1 -> IX-751 art. 122 dal. 3: tikslas panaikintas. -/
theorem ix751_88_1_i_122_abrogato : esito atoIX751 ⟨1, 12200, 300, 0, 20260701⟩ = .articoloAbrogato := by decide +kernel +revert

theorem ix751_88_1_i_49_ok : esito atoIX751 ⟨2, 4900, 100, 0, 20260701⟩ = .ok := by decide +kernel +revert

theorem guasti_ix2206 : guasti atoIX2206 [⟨1, 14016, 0, 0, 20261101⟩, ⟨2, 14016, 0, 0, 20261101⟩, ⟨3, 7900, 0, 0, 20261101⟩] = [(1, .articoloAbrogato), (2, .articoloAbrogato)] := by decide +kernel +revert

/-- IX-2206 art. 140-8 -> IX-2206 art. 140-16: tikslas panaikintas. -/
theorem ix2206_140_8_i_140_16_abrogato : esito atoIX2206 ⟨1, 14016, 0, 0, 20261101⟩ = .articoloAbrogato := by decide +kernel +revert

theorem ix2206_140_8_i_79_ok : esito atoIX2206 ⟨3, 7900, 0, 0, 20261101⟩ = .ok := by decide +kernel +revert

theorem guasti_i1143 : guasti atoI1143 [⟨1, 1602, 0, 0, 20260630⟩, ⟨2, 1700, 100, 0, 20260630⟩] = [(1, .articoloAbrogato)] := by decide +kernel +revert

/-- I-1143 art. 26 -> I-1143 art. 16-2: tikslas panaikintas. -/
theorem i1143_26_i_16_2_abrogato : esito atoI1143 ⟨1, 1602, 0, 0, 20260630⟩ = .articoloAbrogato := by decide +kernel +revert

theorem i1143_26_i_17_ok : esito atoI1143 ⟨2, 1700, 100, 0, 20260630⟩ = .ok := by decide +kernel +revert

end LtLaw.RepertiNew
