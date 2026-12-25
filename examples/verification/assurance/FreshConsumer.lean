import PrefixCover
import LawPorts

/-! A fresh consumer of the frozen prefix checker. Two teams submit one
    simultaneous action each. Utilities are points per slot. 0 reserves,
    1 rushes, 2 calibrates and 3 exits. Staying has gain zero. -/
-- Exhaustive case splits keep generated matchers independent of choice.
set_option backward.match.sparseCases false

namespace NyeStack.Observatory
open Cube Assurance

abbrev Move := Fin 4
abbrev Profile := Move × Move
abbrev Utility := Profile → Nat × Nat

def replace (x : Profile) (west : Bool) (a : Move) : Profile :=
  if west then (x.1,a) else (a,x.2)

def score (u : Utility) (x : Profile) (west : Bool) :=
  if west then (u x).2 else (u x).1

def gain (u : Utility) (x : Profile) (west : Bool) (a : Move) :=
  score u (replace x west a) west - score u x west

def bits (west : Bool) (a : Move) : Bits := [west,a.val ≥ 2,a.val % 2 = 1]

def play (hi lo : Bool) : Move :=
  if hi then (if lo then 3 else 2) else (if lo then 1 else 0)

def read : Bits → Bool × Move
  | [i,a,b] => (i,play a b)
  | _ => (false,0)

theorem allMoves : ∀ i a, read (bits i a) = (i,a) := by decide +kernel

def better (u : Utility) (x : Profile) (limit : Nat) (v : Bits) :=
  decide (limit < gain u x (read v).1 (read v).2)

/-- Every bit string represents a deviation or staying. Every action,
    including exit, has a three-bit preimage. -/
theorem upper {u : Utility} {x : Profile} {limit : Nat} {r : Report}
    (checked : check (better u x limit) [] 3 r = true) (zero : r.total = 0) :
    ∀ i a, gain u x i a ≤ limit := by
  have none := (exactlyOnce checked).2.2.symm.trans zero
  intro i a
  have no := List.countP_eq_zero.mp none _ ((member (bits i a) 3).mpr rfl)
  simp only [better,allMoves,decide_eq_true_eq] at no
  exact Nat.le_of_not_gt no

def row (a b c d : Nat) (i : Move) :=
  match i.val with
  | 0 => a
  | 1 => b
  | 2 => c
  | _ => d

def payoff (a b : Move) : Nat :=
  match a.val with
  | 0 => row 4 0 3 3 b
  | 1 => row 5 1 2 2 b
  | 2 => row 3 1 3 1 b
  | _ => 2

def utility : Utility := fun x => (payoff x.1 x.2,payoff x.2 x.1)

def welfare (x : Profile) : Nat :=
  match x.1.val with
  | 0 => row 10 4 7 5 x.2
  | 1 => row 4 2 3 4 x.2
  | 2 => row 7 3 8 4 x.2
  | _ => row 5 4 4 0 x.2

def audit : Report := .branch (.leaf [false] 0) (.leaf [true] 0)
def rush : Profile := (1,1)
def coordinate : Profile := (2,2)
def reserve : Profile := (0,0)

theorem maxima :
    (∀ i a, gain utility rush i a ≤ 1) ∧ (∀ i, gain utility rush i 3 = 1) ∧
    (∀ i a, gain utility coordinate i a ≤ 0) ∧
    (∀ i a, gain utility reserve i a ≤ 1) ∧ (∀ i, gain utility reserve i 1 = 1) :=
  ⟨upper (r := audit) (by decide +kernel) rfl,by decide +kernel,
   upper (r := audit) (by decide +kernel) rfl,
   upper (r := audit) (by decide +kernel) rfl,by decide +kernel⟩

/-- The old action menu hides both profitable exits. Its zero certificate
    cannot be reused with the full menu. -/
def internalOnly (v : Bits) := decide ((read v).2 ≠ 3) && better utility rush 0 v

theorem omittedExit :
    check internalOnly [] 3 audit = true ∧
    check (better utility rush 0) [] 3 audit = false ∧
    check (better utility rush 0) [] 3 (.branch (.leaf [false] 1) (.leaf [true] 1)) = true ∧
    (∀ i a, a ≠ 3 → gain utility rush i a = 0) ∧
    (∀ i, score utility rush i < score utility (replace rush i 3) i) := by decide +kernel

theorem separateObjective :
    (∀ a b : Move, welfare (a,b) ≤ welfare reserve) ∧
    welfare reserve = 10 ∧ welfare coordinate = 8 ∧ welfare rush = 2 ∧
    (∀ i, score utility (replace coordinate i 0) i = score utility coordinate i) ∧
    (∀ i a, a ≠ 3 → gain utility coordinate i a = 0) ∧
    (∀ i, gain utility reserve i 1 = 1) := by decide +kernel

theorem throughPorts : (words 3).countP (better utility rush 0) = 2 := by
  let c := checker (better utility rush 0)
  let proof := Report.branch (.leaf [false] 1) (.leaf [true] 1)
  exact (show (2:Nat) = _ from recover (validation c (3:Nat) (2:Nat) proof)
    ((needs c (3:Nat) (2:Nat) proof).mpr ⟨trivial,by decide +kernel⟩)).symm
end NyeStack.Observatory
