import Residue
/-! Finite counting with multiplicities and exact interchanged sums. -/
namespace NyeStack.Ticks
set_option genInjectivity false
open Residue

def bit (a : Bool) := if a then 1 else 0
def spike (i j : Nat) := decide (i=j)
def total (f : Nat → Nat) : Nat → Nat
  | 0 => 0
  | n+1 => total f n + f n

theorem step (f : Nat → Nat) (n : Nat) : total f (n+1) = total f n + f n := rfl

theorem constant (v n : Nat) : total (fun _ => v) n = n*v := by
  induction n with
  | zero => exact (Nat.zero_mul _).symm
  | succ n ih => rw [step,ih,Nat.succ_mul]

theorem plus (f g : Nat → Nat) (n : Nat) :
    total (fun i => f i+g i) n = total f n + total g n := by
  induction n with
  | zero => rfl
  | succ n ih => rw [step,step f,step g,ih,cross]

theorem factor (f : Nat → Nat) (k n : Nat) :
    total (fun i => k*f i) n = k*total f n := by
  induction n with
  | zero => rfl
  | succ n ih => rw [step,step f,ih,Nat.mul_add]

theorem exchange (f : Nat → Nat → Nat) (n m : Nat) :
    total (fun i => total (f i) m) n = total (fun j => total (fun i => f i j) n) m := by
  induction n with
  | zero =>
    change 0 = total (fun _ => 0) m
    rw [constant,Nat.mul_zero]
  | succ n ih =>
    rw [step,ih]
    exact (plus (fun j => total (fun i => f i j) n) (f n) m).symm

theorem mono (f g : Nat → Nat) (n : Nat) (h : ∀ i, i<n → f i ≤ g i) :
    total f n ≤ total g n := by
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    exact Nat.add_le_add (ih (fun i l => h i (Nat.lt_succ_of_lt l))) (h n (Nat.lt_succ_self _))

theorem lower (f : Nat → Nat) (n v : Nat) (h : ∀ i, i<n → v ≤ f i) : n*v ≤ total f n :=
  (constant v n) ▸ mono (fun _ => v) f n h

theorem upper (f : Nat → Nat) (n v : Nat) (h : ∀ i, i<n → f i ≤ v) : total f n ≤ n*v :=
  (constant v n) ▸ mono f (fun _ => v) n h

theorem empty (i n : Nat) (l : n ≤ i) : total (fun j => bit (spike i j)) n = 0 := by
  apply Nat.eq_zero_of_le_zero
  have v : ∀ j, j<n → bit (spike i j) ≤ 0 := by
    intro j h
    have no := fun e : i=j => Nat.ne_of_lt (Nat.lt_of_lt_of_le h l) e.symm
    unfold spike
    rw [decide_eq_false no]
    exact Nat.le_refl _
  exact upper _ _ _ v

theorem single (i n : Nat) : total (fun j => bit (spike i j)) n ≤ 1 := by
  induction n with
  | zero => exact Nat.zero_le _
  | succ n ih =>
    rw [step]
    cases Nat.decEq i n with
    | isTrue e =>
      rw [empty i n (Nat.le_of_eq e.symm)]
      unfold spike
      rw [decide_eq_true e]
      exact Nat.le_refl _
    | isFalse e =>
      unfold spike
      rw [decide_eq_false e]
      exact ih

end NyeStack.Ticks
