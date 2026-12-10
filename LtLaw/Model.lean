/-!
# LtLaw v1: modelis

Kiekviena teisės akto nuostata tampa Lean reikšme (adaptuota pagal DVNS Law modelį).

* *Designacija* (straipsnio / dalies numeris) koduojama į `Nat`:
  - paprastuose aktuose: `pagrindas * 100 + poskripis` (poskripis 0 = nėra,
    įterptas straipsnis `72¹` → `7201`, dalies įterpinys `2¹` → `201`);
  - Civiliniame kodekse: `knyga * 10^7 + straipsnis * 100 + poskripis`
    (`6.228⁷` → `6022807`).
  Kodavimas injektyvus akto ribose; medžiai generuojami surūšiuoti pagal kodą.
* Aktų straipsniai, dalys ir punktai laikomi paieškos medžiais, kad branduolys
  (`decide +kernel`) rastų (arba paneigtų) nuostatą keliais žingsniais.
* Data koduojama `YYYYMMDD` skaičiumi (0 = nėra datos).
-/
namespace LtLaw

/-- Designacija, užkoduota kaip `Nat` (žr. failo antraštę). -/
abbrev Desig := Nat

/-- Surūšiuotų designacijų rinkinys kaip paieškos medis. -/
inductive DTree where
  | leaf
  | node (l : DTree) (k : Desig) (r : DTree)
deriving Repr

/-- Narystė medyje: struktūrinis nusileidimas, apskaičiuojamas branduolio. -/
def DTree.mem : DTree → Desig → Bool
  | .leaf, _ => false
  | .node l k r, x => if x < k then l.mem x else if k < x then r.mem x else true

/-- Viena straipsnio dalis su savo punktais. -/
structure Dalis where
  num : Desig
  /-- `YYYYMMDD`, kai dalis tekste palikta kaip „neteko galios“ (0 = galioja). -/
  repealDate : Nat
  punktai : DTree
deriving Repr

/-- Dalių paieškos medis. -/
inductive PTree where
  | leaf
  | node (l : PTree) (d : Dalis) (r : PTree)
deriving Repr

def PTree.find : PTree → Desig → Option Dalis
  | .leaf, _ => none
  | .node l d r, x => if x < d.num then l.find x else if d.num < x then r.find x else some d

/-- Galiojančio teksto straipsnis. -/
structure Straipsnis where
  num : Desig
  /-- `true`, jei galiojančiame tekste straipsnis paliktas kaip panaikintas. -/
  abrogato : Bool
  /-- `YYYYMMDD`, kai straipsnis tekste paliktas kaip „neteko galios“ (0 = nežinoma / galioja). -/
  repealDate : Nat
  /-- `true`, jei dalys oficialiame tekste numeruotos (tik tada jas tikriname). -/
  partsNumerated : Bool
  dalys : PTree
deriving Repr

/-- Straipsnių paieškos medis. -/
inductive STree where
  | leaf
  | node (l : STree) (a : Straipsnis) (r : STree)
deriving Repr

def STree.find : STree → Desig → Option Straipsnis
  | .leaf, _ => none
  | .node l a r, x => if x < a.num then l.find x else if a.num < x then r.find x else some a

/-- Aktas, į kurį galima nukreipti nuorodas. -/
structure Aktas where
  /-- `true`, jei visas aktas pripažintas nebegaliojančiu (TAR būsena). -/
  abrogato : Bool
  /-- `YYYYMMDD` netekimo galios datos (0 = nežinoma / dar galioja). -/
  repealDate : Nat
  straipsniai : STree
  /-- `false`, jei ekstraktorius akto negalėjo patikimai perskaityti. -/
  verificabile : Bool

/-- Nuoroda: straipsnis (0 = visas aktas), dalis ir punktas (0 = nenurodyti),
    `data` = datos, kuria nuoroda vertinama (`YYYYMMDD`, cituojančio akto redakcijos pradžia). -/
structure Rinvio where
  id : Nat
  art : Desig
  dalis : Desig
  punktas : Desig
  data : Nat
deriving Repr

/-- Nuorodos patikrinimo rezultatas. -/
inductive Esito where
  | ok
  | attoAbrogato
  | articoloInesistente
  | articoloAbrogato
  | dalisAbrogato
  | dalisInesistente
  | punktasInesistente
  | nonVerificabile
deriving Repr, DecidableEq

/-- Taisyklė: nuoroda turi rodyti į egzistuojančią, galiojančią nuostatą. -/
def esito (t : Aktas) (r : Rinvio) : Esito :=
  if t.abrogato && (t.repealDate == 0 || t.repealDate <= r.data) then .attoAbrogato else
  if r.art == 0 then .ok else
  if !t.verificabile then .nonVerificabile else
  match t.straipsniai.find r.art with
  | none => .articoloInesistente
  | some a =>
    if a.abrogato && (a.repealDate == 0 || a.repealDate <= r.data) then .articoloAbrogato
    else if r.dalis == 0 || !a.partsNumerated then .ok
    else match a.dalys.find r.dalis with
      | none => .dalisInesistente
      | some d =>
        if d.repealDate != 0 && d.repealDate <= r.data then .dalisAbrogato
        else if r.punktas == 0 then .ok
        else if d.punktai.mem r.punktas then .ok
        else .punktasInesistente

/-- Nepavykusios nuorodos su jų rezultatais. Tuščias sąrašas = visos galioja. -/
def guasti (t : Aktas) (rs : List Rinvio) : List (Nat × Esito) :=
  rs.filterMap fun r => match esito t r with
    | .ok => none
    | e => some (r.id, e)

/-- Designacijos, pasirodančios daugiau nei vieną kartą (teksto tvarka). -/
def duplicati : List Desig → List Desig
  | [] => []
  | a :: t => if t.contains a then a :: duplicati t else duplicati t

end LtLaw
