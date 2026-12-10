/-!
# LtLaw v1: teksto patikros

Paprastos taisyklės, parašytos taip, kad Lean branduolys galėtų jas patikrinti
kiekvienu publikuojamu atveju:

* cituojama data turi egzistuoti kalendoriuje (ne „31 balandžio“,
  ne „29 vasario“ ne keliamaisiais metais);
* du vienodi žodžiai iš eilės („ir ir“) yra refuso požymis;
* žodžių pora, pasikartojanti iškart po savęs, taip pat refuso požymis;
* terminas, jau pasibaigęs paskelbimo dieną, negali būti įvykdytas.
-/
namespace LtLaw.Testo

def arKeliamieji (a : Nat) : Bool := (a % 4 == 0 && a % 100 != 0) || a % 400 == 0

def menesesDienos (m a : Nat) : Nat :=
  match m with
  | 2 => if arKeliamieji a then 29 else 28
  | 4 | 6 | 9 | 11 => 30
  | _ => 31

/-- `true`, jei diena `d`, mėnesio `m`, metų `a` egzistuoja. -/
def dataGalioja (d m a : Nat) : Bool := 1 ≤ m && m ≤ 12 && 1 ≤ d && d ≤ menesesDienos m a

/-- Pozicijos `i`, kuriose žodis `i` lygus žodžiui `i+1`. -/
def pasikartojancios (ws : List String) : List Nat :=
  let rec go : List String → Nat → List Nat
    | a :: b :: t, i => if a == b then i :: go (b :: t) (i + 1) else go (b :: t) (i + 1)
    | _, _ => []
  go ws 0

/-- Pozicijos `i`, kuriose žodžių pora `i, i+1` kartojasi iškart po savęs. -/
def poruPasikartojimas (ws : List String) : List Nat :=
  let rec go : List String → Nat → List Nat
    | a :: b :: c :: d :: t, i =>
      if a == c && b == d then i :: go (b :: c :: d :: t) (i + 1) else go (b :: c :: d :: t) (i + 1)
    | _, _ => []
  go ws 0

/-- Terminas (`YYYYMMDD`) jau pasibaigęs paskelbimo dieną (`YYYYMMDD`). -/
def terminasPasibaiges (terminas publikavimas : Nat) : Bool := terminas < publikavimas

example : dataGalioja 29 2 2024 = true := by decide
example : dataGalioja 29 2 2023 = false := by decide
example : dataGalioja 31 4 2012 = false := by decide
example : pasikartojancios ["tarybos", "ir", "ir", "oposicijos"] = [1] := by decide
example : poruPasikartojimas ["pagal", "šio", "pagal", "šio", "kodekso"] = [0] := by decide
example : terminasPasibaiges 20200101 20251209 = true := by decide

end LtLaw.Testo
