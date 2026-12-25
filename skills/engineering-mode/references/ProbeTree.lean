import Hole
import Ticks
/-!
A deterministic policy chooses its next coordinate from previous
answers. Coordinates outside the stated input length have the public
value false. Every probe, including a repeated one, costs one.
-/
namespace NyeStack.ProbeTree
set_option genInjectivity false
open Ticks
abbrev Bits := Nat → Bool
def off : Bits := fun _ => false

inductive Tree where
  | leaf (answer : Bool)
  | ask (index : Nat) (zero one : Tree)

def out (x : Bits) : Tree → Bool
  | .leaf b => b
  | .ask i l r => if x i then out x r else out x l
def cost (x : Bits) : Tree → Nat
  | .leaf _ => 0
  | .ask i l r => (if x i then cost x r else cost x l)+1

def changes (t : Tree) (i : Nat) := bit (decide (out off t ≠ out (spike i) t))

theorem limit (t : Tree) (n : Nat) : total (changes t) n ≤ cost off t := by
  induction t with
  | leaf b =>
    have z : ∀ i, i<n → changes (.leaf b) i ≤ 0 := by
      intro i _
      change bit (decide (b ≠ b)) ≤ 0
      rw [decide_eq_false (fun w => w rfl)]
      exact Nat.le_refl _
    exact upper _ _ _ z
  | ask j l r ih _ =>
    have h : ∀ i, i<n → changes (.ask j l r) i ≤ changes l i + bit (spike j i) := by
      intro i _
      cases Nat.decEq i j with
      | isTrue e =>
        have u : ∀ b, bit b ≤ 1 := by intro b; cases b <;> decide
        apply Nat.le_trans (u _)
        have w : spike j i = true := decide_eq_true e.symm
        rw [w]
        exact Nat.le_add_left _ _
      | isFalse e =>
        have w : out (spike i) (.ask j l r) = out (spike i) l := by
          change (if decide (i=j) then out _ r else out _ l) = _
          rw [decide_eq_false e]
          rfl
        unfold changes
        rw [w]
        exact Nat.le_add_right _ _
    have q := mono _ _ n h
    rw [plus] at q
    exact Nat.le_trans q (Nat.add_le_add ih (single j n))

theorem indistinguishable (t : Tree) (n : Nat) (l : cost off t < n) :
    ∃ i, i < n ∧ out off t = out (spike i) t := by
  have z : ∀ i, out off t = out (spike i) t ∨ ¬out off t = out (spike i) t :=
    fun _ => Decidable.em _
  rcases Hole.witness n _ z with ok|no
  · exact ok
  have h : ∀ i, i<n → 1 ≤ changes t i := by
    intro i s
    unfold changes
    rw [decide_eq_true (no i s)]
    exact Nat.le_refl _
  have w := Nat.le_trans (lower _ _ _ h) (limit t n)
  rw [Nat.mul_one] at w
  exact False.elim (Nat.not_le_of_lt l w)

theorem exactLower (t : Tree) (n : Nat) (z : out off t = false)
    (h : ∀ i, i<n → out (spike i) t = true) : n ≤ cost off t := by
  apply Nat.le_of_not_lt
  intro l
  obtain ⟨i,e,w⟩ := indistinguishable t n l
  rw [z,h i e] at w
  cases w

def scan (j : Nat) : Nat → Tree
  | 0 => .leaf false
  | k+1 => .ask (j+k) (scan j k) (.leaf true)

theorem scanOff (j k : Nat) :
    out off (scan j k) = false ∧ cost off (scan j k) = k := by
  induction k with
  | zero => exact ⟨rfl,rfl⟩
  | succ k ih => exact ⟨ih.1,congrArg Nat.succ ih.2⟩

theorem price (x : Bits) (j k : Nat) : cost x (scan j k) ≤ k := by
  induction k with
  | zero => exact Nat.le_refl _
  | succ k ih =>
    change (if x (j+k) then 0 else cost x (scan j k))+1 ≤ k+1
    apply Nat.succ_le_succ
    split
    · exact Nat.zero_le _
    · exact ih

theorem hit (j k i : Nat) (l : j ≤ i) (u : i < j+k) : out (spike i) (scan j k) = true := by
  induction k with
  | zero => exact False.elim (Nat.not_le_of_lt u l)
  | succ k ih =>
    change (if decide (i=j+k) then true else out (spike i) (scan j k)) = true
    cases Nat.eq_or_lt_of_le (show i ≤ j+k from Nat.le_of_lt_succ u) with
    | inl e => rw [decide_eq_true e]; rfl
    | inr e => rw [decide_eq_false (Nat.ne_of_lt e)]; exact ih e

theorem tight (n : Nat) :
    out off (scan 0 n) = false ∧ cost off (scan 0 n) = n ∧
    (∀ i, i<n → out (spike i) (scan 0 n) = true) ∧
    (∀ x, cost x (scan 0 n) ≤ n) :=
  ⟨(scanOff _ _).1,(scanOff _ _).2,
    fun i l => hit 0 n i (Nat.zero_le _) (by rw [Nat.zero_add]; exact l),
    fun x => price x _ _⟩

end NyeStack.ProbeTree
