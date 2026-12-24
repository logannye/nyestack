import Weighted

/-! A fixed adjudicated roster. A row may summarize a block of identical
decisions by an explicit multiplicity. There is no extrapolation. -/
namespace NyeStack.Adjudication
open Weighted
set_option genInjectivity false

abbrev Decision := Bool × Bool
abbrev Panel := Rows Decision
def reported (d : Decision) := score d.1
def actual (d : Decision) := score d.2
def missed (d : Decision) := score (!d.1 && d.2)
def extra (d : Decision) := score (d.1 && !d.2)
def agree (d : Decision) := score (d.1 == d.2)

theorem one (d : Decision) : reported d + missed d = actual d + extra d := by
  obtain ⟨a,b⟩ := d
  cases a <;> cases b <;> rfl

theorem split (a b c d : Nat) : (a+b)+(c+d) = (a+c)+(b+d) := by
  rw [Nat.add_assoc,← Nat.add_assoc b,Nat.add_comm b c,Nat.add_assoc c,Nat.add_assoc]

theorem paired (xs : Panel) :
    integral reported xs + integral missed xs = integral actual xs + integral extra xs := by
  induction xs with
  | nil => rfl
  | cons row rows ih =>
    obtain ⟨d,w⟩ := row
    change w * reported d + integral reported rows + (w * missed d + integral missed rows) =
      w * actual d + integral actual rows + (w * extra d + integral extra rows)
    rw [split,← Nat.mul_add,one,ih,Nat.mul_add,split (w * actual d)]

theorem cancel {x y : Nat} (w : Nat) (h : x+w=y+w) : x = y := by
  induction w with
  | zero => exact h
  | succ w ih => exact ih (Nat.succ.inj h)

theorem correction (xs : Panel) (candidate : Nat) :
    integral reported xs + integral missed xs = candidate + integral extra xs ↔
    candidate = integral actual xs := by
  rw [paired]
  exact ⟨fun h => (cancel _ h).symm,fun h => congrArg (fun t => t + integral extra xs) h.symm⟩

def first : Panel := [((true,true),14),((true,false),4),((false,false),2)]
def second : Panel := [((true,true),16),((false,true),1),((false,false),3)]

theorem corrected : integral actual first = 14 ∧ integral actual second = 17 :=
  ⟨((correction first 14).mp rfl).symm,((correction second 17).mp rfl).symm⟩

theorem reversal :
    mass first + mass second = 40 ∧ integral agree first + integral agree second = 35 ∧
    integral reported second < integral reported first ∧ integral actual first < integral actual second :=
  ⟨rfl,rfl,show 16 < 18 by decide,show 14 < 17 by decide⟩

end NyeStack.Adjudication
