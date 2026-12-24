import Weighted
import Residual
/-!
Condition on one fixed observation. Exact numerators and positive
denominators are retained. All decision thresholds and tolerances use
the same conditional denominator. Nothing estimates the law from data.
-/
namespace NyeStack.Posterior
set_option genInjectivity false
open Weighted
variable {S : Type}

def keep (e : S → Bool) : Rows S → Rows S
  | [] => []
  | (x,w) :: rs => if e x then (x,w)::keep e rs else keep e rs

theorem nextRow (e : S → Bool) (x : S) (w : Nat) (rs : Rows S) :
    keep e ((x,w)::rs) = if e x then (x,w)::keep e rs else keep e rs := rfl

theorem select (e : S → Bool) (f : S → Nat) (rs : Rows S) :
    integral f (keep e rs) = integral (fun x => if e x then f x else 0) rs := by
  induction rs with
  | nil => rfl
  | cons u rs ih =>
    obtain ⟨x,w⟩ := u
    change integral f (keep e ((x,w)::rs)) = w * (if e x then f x else 0) + _
    rw [nextRow]
    cases h : e x with
    | true => exact congrArg (w*f x + ·) ih
    | false => exact ih.trans (Nat.zero_add _).symm

def count (p : Law S) (e : S → Bool) := integral (fun x => score (e x)) p.rows

def condition (p : Law S) (e : S → Bool) (h : 0 < count p e) : Law S where
  rows := keep e p.rows
  positive := by rw [mass,select]; exact h

theorem conditional (p : Law S) (e f : S → Bool) (h : 0 < count p e) :
    expectation (condition p e h) (fun x => score (f x)) =
    (count p (fun x => e x && f x),count p e) := by
  change (integral (fun x => score (f x)) (keep e p.rows),mass (keep e p.rows)) = _
  rw [mass,select,select]
  have a (rs : Rows S) :
      integral (fun x => if e x then score (f x) else 0) rs =
      integral (fun x => score (e x && f x)) rs := by
    induction rs with
    | nil => rfl
    | cons r rs ih =>
      obtain ⟨x,w⟩ := r
      change w*(if e x then score (f x) else 0) + integral _ rs =
        w*score (e x && f x) + integral _ rs
      rw [ih]
      cases e x <;> rfl
  rw [a]
  rfl

theorem complement (p : Law S) (f : S → Bool) :
    count p f + count p (fun x => !f x) = mass p.rows := by
  unfold count mass
  generalize p.rows = rs
  induction rs with
  | nil => rfl
  | cons u rs ih =>
    obtain ⟨x,w⟩ := u
    change w*score (f x) + integral _ rs + (w*score (!f x) + integral _ rs) =
      w*1 + integral _ rs
    rw [Nat.add_assoc,←Nat.add_assoc (integral (fun x => score (f x)) rs),
        Nat.add_comm (integral (fun x => score (f x)) rs),
        Nat.add_assoc (w*score (!f x)),ih,←Nat.add_assoc,←Nat.mul_add]
    cases f x <;> rfl

def decision (cut n : Nat) := if cut ≤ n then true else false

theorem stable (cut n guess width : Nat) (near : Residual.Near width n guess)
    (margin : n+width < cut ∨ cut+width ≤ n) :
    decision cut guess = decision cut n := by
  cases margin with
  | inl low =>
    have small := Nat.lt_of_le_of_lt near.2 low
    have real := Nat.lt_of_le_of_lt (Nat.le_add_right n width) low
    unfold decision
    split
    · rename_i h; exact False.elim ((Nat.not_lt_of_le h) small)
    · split
      · rename_i h; exact False.elim ((Nat.not_lt_of_le h) real)
      · rfl
  | inr high =>
    have big : cut ≤ guess := by
      apply Residual.cancel width
      rw [Nat.add_comm width,Nat.add_comm width]
      exact Nat.le_trans high near.1
    have real := Nat.le_trans (Nat.le_add_right cut width) high
    unfold decision
    split
    · first | rfl | split <;> first | rfl | contradiction
    · rename_i h; exact False.elim (h big)

/-- Fair hidden bit. Each reading matches it independently in nine of
    ten equally weighted cases conditional on the hidden bit. -/
abbrev Input := Bool × Bool × Bool
def joint : Law Input :=
  ⟨[((false,false,false),81),((false,false,true),9),
    ((false,true,false),9),((false,true,true),1),
    ((true,false,false),1),((true,false,true),9),
    ((true,true,false),9),((true,true,true),81)],by decide⟩

def readX (x : Input) := x.2.1
def readY (x : Input) := x.2.2
def oppositeX (x : Input) := !readX x

theorem factors (z x y : Bool) :
    count joint (fun u => (u.1 == z) && (readX u == x) && (readY u == y)) =
    (if x == z then 9 else 1)*(if y == z then 9 else 1) := by
  cases z <;> cases x <;> cases y <;> rfl

theorem prediction :
    expectation (condition joint readX (by decide)) (fun x => score (readY x)) = (82,100) ∧
    expectation (condition joint oppositeX (by decide)) (fun x => score (readY x)) = (18,100) :=
  ⟨conditional joint readX readY _,conditional joint oppositeX readY _⟩

theorem robust (guess : Nat) (h : Residual.Near 32 82 guess) :
    decision 50 guess = true := stable 50 82 guess 32 h (.inr (Nat.le_refl _))

theorem pooled :
    expectation joint (fun x => score (readY x)) = (100,200) ∧
    decision 50 50 ≠ decision 50 18 ∧ decision 50 49 ≠ decision 50 82 ∧
    Residual.Near 33 82 49 := ⟨rfl,by decide,by decide,by decide,by decide⟩

end NyeStack.Posterior
