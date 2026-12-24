import Draws

/-!
A learner sees n labeled draws with replacement. At the common input
the label is false. At the other input its unknown value is b. The two
outputs of the returned classifier are fixed after the learner draws
its coins. The test compares population error with the strict threshold
e/(e+u). All probabilities use exact integer weights.
-/
namespace NyeStack.RareLabel
set_option genInjectivity false
open Weighted Draws

abbrev Classifier := Bool × Bool
abbrev Learner := Kernel Trace Classifier

def risk (x y : Nat) (b : Bool) (c : Classifier) :=
  (if c.1 then x else 0) + (if c.2 = b then 0 else y)

def bad (x y e u : Nat) (b : Bool) (c : Classifier) :=
  if e * (x+y) < (e+u) * risk x y b c then 1 else 0

def failure (L : Learner) (x y e u n : Nat) (b : Bool) :=
  draw x y b (fun t => integral (bad x y e u b) (L.atRow t).rows) [] n

def blank : Nat → Trace
  | 0 => []
  | n+1 => none :: blank n

theorem retained (x y n : Nat) (b : Bool) (f : Trace → Nat) (k : Nat) :
    x^n * f (blank (k+n)) ≤ draw x y b f (blank k) n := by
  induction n generalizing k with
  | zero =>
    rw [Nat.pow_zero,Nat.one_mul]
    exact Nat.le_refl _
  | succ n ih =>
    rw [draw,Nat.pow_succ,Nat.mul_comm _ x,regroup,Nat.add_succ,← Nat.succ_add]
    exact Nat.le_trans (Nat.mul_le_mul_left x (ih (k+1))) (Nat.le_add_right _ _)

theorem pair (x y e u : Nat) (h : e*(x+y) < (e+u)*y) (c : Classifier) :
    1 ≤ bad x y e u false c + bad x y e u true c := by
  have wrong (b : Bool) (hb : c.2 ≠ b) : bad x y e u b c = 1 := by
    have hy : y ≤ risk x y b c := by
      unfold risk
      split <;> try split
      all_goals first | exact False.elim (hb (by assumption)) | exact Nat.le_add_left _ _
    have lt := Nat.lt_of_lt_of_le h (Nat.mul_le_mul_left (e+u) hy)
    unfold bad
    split
    · rfl
    · rename_i contra; exact False.elim (contra lt)
  cases d : c.2 with
  | false =>
    rw [wrong true (fun h' => Bool.noConfusion (d.symm.trans h'))]
    exact Nat.le_add_left _ _
  | true =>
    rw [wrong false (fun h' => Bool.noConfusion (d.symm.trans h'))]
    exact Nat.le_add_right _ _

theorem both (x y e u : Nat) (h : e*(x+y) < (e+u)*y) (r : Rows Classifier) :
    mass r ≤ integral (bad x y e u false) r + integral (bad x y e u true) r := by
  induction r with
  | nil => exact Nat.le_refl _
  | cons row rest ih =>
    obtain ⟨c,w⟩ := row
    have h' := Nat.add_le_add (Nat.mul_le_mul_left w (pair _ _ _ _ h c)) ih
    rw [Nat.mul_add,Nat.add_assoc,← Nat.add_assoc (w * bad _ _ _ _ true _),
      Nat.add_comm (w * bad _ _ _ _ true _) (integral _ _),
      Nat.add_assoc (integral _ _),← Nat.add_assoc] at h'
    exact h'

theorem converse (L : Learner) (x y e u n : Nat) (h : e*(x+y) < (e+u)*y) :
    ∃ b, x^n * L.denominator ≤ 2 * failure L x y e u n b := by
  have c := both _ _ _ _ h (L.atRow (blank n)).rows
  rw [L.common] at c
  have t := Nat.mul_le_mul_left (x^n) c
  rw [Nat.mul_add] at t
  have low (b : Bool) := retained x y n b
    (fun v => integral (bad x y e u b) (L.atRow v).rows) 0
  have f := low false
  have g := low true
  rw [Nat.zero_add] at f g
  have sum : x^n * L.denominator ≤ failure L x y e u n false + failure L x y e u n true :=
    Nat.le_trans t (Nat.add_le_add f g)
  cases Nat.le_total (failure L x y e u n false) (failure L x y e u n true) with
  | inl h' =>
    refine ⟨true,?_⟩
    rw [Nat.mul_comm 2,Nat.mul_succ,Nat.mul_one]
    exact Nat.le_trans sum (Nat.add_le_add_right h' _)
  | inr h' =>
    refine ⟨false,?_⟩
    rw [Nat.mul_comm 2,Nat.mul_succ,Nat.mul_one]
    exact Nat.le_trans sum (Nat.add_le_add_left h' _)

def saved : Trace → Option Bool
  | [] => none
  | none :: rest => saved rest
  | some b :: _ => some b

def strategy : Learner where
  atRow t := ⟨[((false,(saved t).getD false),1),((false,(saved t).getD true),1)],Nat.zero_lt_succ 1⟩
  denominator := 2
  nonzero := Nat.zero_lt_succ 1
  common _ := rfl

def cost (x y e u : Nat) (b : Bool) (t : Trace) :=
  integral (bad x y e u b) (strategy.atRow t).rows

def loss (x y e u : Nat) := if e*(x+y) < (e+u)*y then 1 else 0

theorem classified (x y e u : Nat) (b : Bool) (t : Trace) (s : saved t = some b) :
    cost x y e u b t = 0 := by
  have ok : bad x y e u b (false,b) = 0 := by
    have hr : risk x y b (false,b) = 0 := by cases b <;> rfl
    unfold bad
    rw [hr,Nat.mul_zero]
    split
    · rename_i h; exact False.elim (Nat.not_lt_zero _ h)
    · rfl
  change 1 * bad x y e u b (false,(saved t).getD false) +
    (1 * bad x y e u b (false,(saved t).getD true) + 0) = 0
  rw [s]
  change 1 * bad x y e u b (false,b) + (1 * bad x y e u b (false,b) + 0) = 0
  rw [ok]

theorem coin (x y e u : Nat) (b : Bool) (t : Trace) (s : saved t = none) :
    cost x y e u b t = loss x y e u := by
  have ok (a : Bool) : bad x y e u a (false,a) = 0 := by
    have hr : risk x y a (false,a) = 0 := by cases a <;> rfl
    unfold bad
    rw [hr,Nat.mul_zero]
    split
    · rename_i h; exact False.elim (Nat.not_lt_zero _ h)
    · rfl
  have err (a c : Bool) (h : risk x y a (false,c) = y) :
      bad x y e u a (false,c) = loss x y e u := by
    unfold bad
    rw [h]
    rfl
  change 1 * bad x y e u b (false,(saved t).getD false) +
    (1 * bad x y e u b (false,(saved t).getD true) + 0) = _
  rw [s,Nat.one_mul,Nat.one_mul]
  change bad x y e u b (false,false) + bad x y e u b (false,true) = _
  cases b with
  | false => rw [ok,Nat.zero_add,err false true (Nat.zero_add y)]
  | true => rw [ok,err true false (Nat.zero_add y),Nat.add_zero]

theorem learned (x y e u n : Nat) (b : Bool) (t : Trace) (s : saved t = some b) :
    draw x y b (cost x y e u b) t n = 0 := by
  induction n generalizing t with
  | zero => exact classified _ _ _ _ _ _ s
  | succ n ih =>
    rw [draw,ih (none :: t) s,ih (some b :: t) rfl,Nat.mul_zero,Nat.mul_zero]

theorem achieve (x y e u n : Nat) (b : Bool) :
    failure strategy x y e u n b = x^n * loss x y e u := by
  suffices ∀ t, saved t = none → draw x y b (cost x y e u b) t n = x^n * loss x y e u from
    this [] rfl
  induction n with
  | zero =>
    intro t s
    rw [draw,coin _ _ _ _ _ _ s,Nat.pow_zero,Nat.one_mul]
  | succ n ih =>
    intro t s
    rw [draw,learned _ _ _ _ _ _ (some b :: t) rfl,ih (none :: t) s,
      Nat.pow_succ,Nat.mul_comm _ x,regroup,Nat.mul_zero,Nat.add_zero]

theorem endpoint :
    failure strategy 3 1 1 3 4 false = 0 ∧ failure strategy 299 101 1 3 4 true = 299^4 := by
  rw [achieve,achieve]
  exact ⟨rfl,rfl⟩

end NyeStack.RareLabel
