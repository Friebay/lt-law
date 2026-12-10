import LtLaw.Model
import LtLaw.Testo
import LtLaw.Gen.CK
import LtLaw.Gen.BK
import LtLaw.Gen.BPK
import LtLaw.Gen.CPK
import LtLaw.Gen.DK
import LtLaw.Gen.ANK
import LtLaw.Gen.ABTI
import LtLaw.Gen.KEL
import LtLaw.Gen.VVT

namespace LtLaw.Reperti
open LtLaw LtLaw.Gen

theorem guasti_ck : guasti atoCK rinviaiCK = [(34, .dalisAbrogato), (35, .dalisAbrogato), (90, .articoloAbrogato)] := by decide +kernel +revert
theorem guasti_bk : guasti atoBK rinviaiBK = [(86, .articoloAbrogato)] := by decide +kernel +revert
theorem guasti_bpk : guasti atoBPK rinviaiBPK = [] := by decide +kernel +revert
theorem guasti_cpk : guasti atoCPK rinviaiCPK = [] := by decide +kernel +revert
theorem guasti_dk : guasti atoDK rinviaiDK = [] := by decide +kernel +revert
theorem guasti_ank : guasti atoANK rinviaiANK = [(1502, .articoloAbrogato)] := by decide +kernel +revert
theorem guasti_abti : guasti atoABTI rinviaiABTI = [] := by decide +kernel +revert
theorem guasti_kel : guasti atoKEL rinviaiKEL = [] := by decide +kernel +revert
theorem guasti_vvt : guasti atoVVT rinviaiVVT = [] := by decide +kernel +revert

/-- CK art. 2.55 -> CK art. 2.44 dal. 3: tikslas panaikintas 20261209. -/
theorem ck_art_2_55_i_ck_2_44_abrogato : esito atoCK ⟨34, 20004400, 300, 0, 20261209⟩ = .dalisAbrogato := by decide +kernel +revert

/-- CK art. 2.58 -> CK art. 2.44 dal. 3: tikslas panaikintas 20261209. -/
theorem ck_art_2_58_i_ck_2_44_abrogato : esito atoCK ⟨35, 20004400, 300, 0, 20261209⟩ = .dalisAbrogato := by decide +kernel +revert

/-- CK art. 3.38 -> CK art. 3.21 dal. 3: tikslas panaikintas 20261209. -/
theorem ck_art_3_38_i_ck_3_21_abrogato : esito atoCK ⟨90, 30002100, 300, 0, 20261209⟩ = .articoloAbrogato := by decide +kernel +revert

/-- BK art. 81 -> BK art. 94: tikslas panaikintas 20260703. -/
theorem bk_art_81_i_bk_94_abrogato : esito atoBK ⟨86, 9400, 0, 0, 20260703⟩ = .articoloAbrogato := by decide +kernel +revert

/-- ANK art. 608 -> ANK art. 243-1 dal. 1: tikslas panaikintas 20261101. -/
theorem ank_art_608_i_ank_243_1_abrogato : esito atoANK ⟨1502, 24301, 100, 0, 20261101⟩ = .articoloAbrogato := by decide +kernel +revert

theorem dk_137_egzistuoja : esito atoDK ⟨30, 13700, 100, 0, 20261101⟩ = .ok := by decide +kernel +revert

theorem ck_6228_7_ok : esito atoCK ⟨190, 60022807, 600, 0, 20261209⟩ = .ok := by decide +kernel +revert

theorem bk_147_2_ok : esito atoBK ⟨198, 14702, 200, 0, 20260901⟩ = .ok := by decide +kernel +revert

theorem be_dublikatu_kel : duplicati [100, 200, 300, 400, 500, 600, 700, 800, 801, 802, 803, 804, 805, 806, 900, 901, 1000, 1001, 1100, 1200, 1300, 1400, 1500, 1600, 1700, 1701, 1800, 1801, 1802, 1900, 2000, 2100, 2200, 2300, 2400, 2500, 2600, 2700, 2800, 2900, 3000, 3100, 3200, 3300, 3400, 3500, 3600, 3700, 3800, 3900, 3901, 3902, 4000, 4100, 4200, 4300, 4400, 4500, 4600, 4700, 4800, 4900, 5000, 5100, 5200, 5300, 5400, 5500, 5600, 5700, 5800] = [] := by decide +kernel +revert

theorem be_dublikatu_vvt : duplicati [100, 200, 300, 400, 401, 402, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 1601, 1602, 1700, 1800, 1900, 2000, 2100, 2200, 2201, 2300, 2400, 2401, 2500, 2600, 2700, 2701, 2800, 2900, 2901, 3000, 3100, 3200, 3300, 3400, 3500, 3600, 3700, 3800, 3900, 4000, 4100, 4200, 4300, 4400, 4500, 4600, 4700, 4800, 4900, 5000, 5100, 5200, 5300, 5400, 5500, 5600, 5700, 5800, 5900, 6000, 6100, 6200, 6300, 6400, 6500, 6600, 6700, 6800, 6900, 7000, 7100, 7200, 7300, 7400, 7500] = [] := by decide +kernel +revert

theorem be_dublikatu_abti : duplicati [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 1700, 1800, 1900, 2000, 2100, 2200, 2300, 2400, 2500, 2600, 2700, 2800, 2900, 3000, 3100, 3200, 3300, 3400, 3500, 3600, 3700, 3800, 3900, 4000, 4100, 4200, 4300, 4400, 4500, 4600, 4700, 4800, 4900, 5000, 5100, 5200, 5300, 5400, 5500, 5600, 5700, 5800, 5900, 6000, 6100, 6200, 6300, 6400, 6500, 6600, 6700, 6800, 6900, 7000, 7100, 7200, 7300, 7400, 7500, 7600, 7700, 7800, 7900, 7901, 7902, 8000, 8100, 8200, 8300, 8400, 8500, 8600, 8700, 8800, 8900, 9000, 9100, 9200, 9300, 9400, 9500, 9600, 9700, 9800, 9900, 10000, 10100, 10200, 10300, 10400, 10500, 10600, 10700, 10800, 10900, 11000, 11100, 11200, 11300, 11400, 11500, 11600, 11700, 11800, 11900, 12000, 12100, 12200, 12201, 12202, 12203, 12400, 12500, 12600, 12601, 12602, 12603, 12604, 12605, 12606, 12607, 12608, 12609, 12610, 12611, 12612, 12613, 12614, 12615, 12700, 12800, 12900, 13000, 13100, 13101, 13102, 13103, 13104, 13105, 13106, 13200, 13300, 13400, 13500, 13600, 13700, 13800, 13900, 14000, 14100, 14200, 14300, 14400, 14500, 14600, 14700, 14800, 14900, 15000, 15100, 15200, 15300, 15400, 15500, 15600, 15700, 15800, 15900, 16000, 16100, 16200, 16300, 16400, 16500, 16600] = [] := by decide +kernel +revert

end LtLaw.Reperti
