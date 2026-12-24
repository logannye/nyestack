import Weighted

/-!
Uniform purchase from a finite list of eligible choices. A signed
gain has two nonnegative parts on the same denominator. A common
reference must use the same update budget as the proposed choice.
-/
namespace NyeStack.ChoiceGain
set_option genInjectivity false
open Weighted
variable {X : Type}

def tickets : List X → Rows X
  | [] => []
  | a :: as => (a,1) :: tickets as

def sum (f : X → Nat) : List X → Nat
  | [] => 0
  | a :: as => f a + sum f as

theorem count (f : X → Nat) (as : List X) :
    integral f (tickets as) = sum f as := by
  induction as with
  | nil => rfl
  | cons a as ih =>
    change 1 * f a + integral f (tickets as) = f a + sum f as
    rw [Nat.one_mul,ih]

theorem size (as : List X) : mass (tickets as) = as.length := by
  induction as with
  | nil => rfl
  | cons a as ih =>
    change 1 + mass (tickets as) = as.length+1
    rw [ih,Nat.add_comm]

def uniform (as : List X) (ok : 0 < as.length) : Law X :=
  ⟨tickets as,by rw [size]; exact ok⟩

theorem gain (as : List X) (ok : 0 < as.length) (score : X → Nat) (ref : Nat) :
    expectation (uniform as ok) score = (sum score as,as.length) ∧
    expectation (uniform as ok) (fun _ => ref) = (ref * as.length,as.length) := by
  change (integral score (tickets as),mass (tickets as)) = _ ∧
    (integral (fun _ => ref) (tickets as),mass (tickets as)) = _
  rw [constant _ ref (fun _ => rfl),size,count]
  exact ⟨rfl,rfl⟩

theorem confounded (after same before : Nat) (h : after = same) (extra : before < same) :
    before < after ∧ ¬ same < after := by
  rw [h]
  exact ⟨extra,Nat.lt_irrefl _⟩

def distance (a b : Nat) := (a-b)+(b-a)
def first (t a b : Nat) := if distance t a ≤ distance t b then a else b
def nearest (t extra : Nat) := first t 0 (first t extra 28)
def label (cut x : Nat) := if cut ≤ x then 1 else 0
def correct (cut extra i : Nat) :=
  let t := 2*i+1
  if label cut (nearest t extra) = label cut t then 1 else 0

def score (cut extra : Nat) :=
  sum (correct cut extra) [0,1,2,3,4,5,6,7,8,9,10,11,12,13]

def pool := [18,22,26]
def report (c : Nat) := (score c 28,score c 18,score c 22,score c 26,sum (score c) pool)

theorem worlds :
    (∀ x, x = 0 ∨ 18 ≤ x → label 10 x = label 12 x) ∧
    report 10 = (12,14,13,12,39) ∧ report 12 = (13,13,14,13,40) := by
  refine ⟨?_,rfl,rfl⟩
  intro x h
  cases h with
  | inl z => rw [z]; rfl
  | inr l =>
    have a : 10 ≤ x := Nat.le_trans (by decide : 10 ≤ 18) l
    have b : 12 ≤ x := Nat.le_trans (by decide : 12 ≤ 18) l
    unfold label
    split <;> try split
    all_goals first | rfl | exact False.elim ((by assumption : ¬ 10 ≤ x) a) |
      exact False.elim ((by assumption : ¬ 12 ≤ x) b)

end NyeStack.ChoiceGain
