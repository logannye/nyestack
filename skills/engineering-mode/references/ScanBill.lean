import Residue
/-! Charge advances at the cursor, including work repeated after a
backward restart. Endpoints and successful comparisons are distinct. -/
namespace NyeStack.ScanBill
set_option genInjectivity false
open Residue

inductive Trace : Nat → Nat → Nat → Nat → Prop
  | last (x step : Nat) : Trace x (x+step) step 0
  | row {start step reset next finish cost debt : Nat}
      (link : start+step = next+reset) (tail : Trace next finish cost debt) :
      Trace start finish (step+cost) (reset+debt)

variable {start finish cost debt : Nat}

theorem identity (h : Trace start finish cost debt) :
    start+cost = finish+debt := by
  induction h with
  | last => rfl
  | @row start step reset next finish cost debt e _ ih =>
    rw [← Nat.add_assoc,e,Nat.add_assoc,Nat.add_comm reset cost,← Nat.add_assoc,ih,
      Nat.add_assoc,Nat.add_comm debt reset]

theorem cap (h : Trace start finish cost debt) (budget : Nat) :
    cost ≤ budget ↔ finish+debt ≤ start+budget := by
  rw [← identity h]
  exact ⟨fun v => Nat.add_le_add_left v _,fun u => Nat.le_of_not_lt
    (fun lt => Nat.not_le_of_lt (Nat.add_lt_add_left lt _) u)⟩

theorem repeatWork (n step : Nat) :
    Trace 0 step (n*step+step) (n*step) := by
  induction n with
  | zero =>
    rw [Nat.zero_mul,Nat.zero_add]
    have a := Trace.last 0 step
    rw [Nat.zero_add] at a
    exact a
  | succ n ih =>
    have a := Trace.row (start:=0) (step:=step) (reset:=step) rfl ih
    rw [Nat.succ_mul,Nat.add_comm (n*step),Nat.add_assoc]
    exact a

theorem exactCharge (n step : Nat) {paid : Nat} (h : Trace 0 step paid (n*step)) :
    paid = n*step+step := by
  have u := (identity h).trans (identity (repeatWork n step)).symm
  exact cancel _ _ _ u

theorem rescans : Trace 0 15 (3+(7+(10+13))) (3+(6+9)) :=
  Trace.row (next:=0) (reset:=3) (step:=3) rfl
    (Trace.row (next:=1) (reset:=6) (step:=7) rfl
      (Trace.row (next:=2) (reset:=9) (step:=10) rfl (Trace.last 2 13)))

theorem ordered : Trace 0 15 (3+(4+(4+4))) 0 :=
  Trace.row (next:=3) (reset:=0) (step:=3) rfl
    (Trace.row (next:=7) (reset:=0) (step:=4) rfl
      (Trace.row (next:=11) (reset:=0) (step:=4) rfl (Trace.last 11 4)))

theorem sameEnd :
    Trace 0 15 15 0 ∧ Trace 0 15 33 18 ∧ ¬(33 ≤ 2*4*4) :=
  ⟨ordered,rescans,fun q => (by decide : ¬(15+18 ≤ 0+2*4*4)) ((cap rescans 32).mp q)⟩

end NyeStack.ScanBill
