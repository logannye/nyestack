import ProbeTree
/-!
Finite mixtures of deterministic trees. A seed is fixed before
selecting the input. Count mistakes separately for each possible
input. The zero transcript alone suffices for both cost converses.
-/
namespace NyeStack.ProbeBounds
set_option genInjectivity false
open Weighted Residue Ticks ProbeTree
abbrev Policy := Nat → Tree

def good (p : Policy) (r : Nat) := bit (!(out off (p r)))
def miss (p : Policy) (r i : Nat) := bit (!(out (spike i) (p r)))
def errors (p : Policy) (s n : Nat) := total (fun r => total (miss p r) n) s
def charges (p : Policy) (s : Nat) := total (fun r => cost off (p r)) s
def Accurate (p : Policy) (s n : Nat) :=
  0 < s ∧ 2*s ≤ 3*total (good p) s ∧ ∀ i, i < n →
    3*total (fun r => miss p r i) s ≤ s
def Hard (p : Policy) (s q : Nat) := ∀ r, r < s → ∀ x, cost x (p r) ≤ q

variable {p : Policy} {s n q : Nat}

theorem line (p : Policy) (r n : Nat) (h : out off (p r) = false) :
    n ≤ cost off (p r) + total (miss p r) n := by
  have point : ∀ i, i < n → 1 ≤ changes (p r) i + miss p r i := by
    intro i _
    unfold changes miss
    rw [h]
    cases out (spike i) (p r) <;> decide
  have w := lower _ _ _ point
  rw [Nat.mul_one,plus] at w
  exact Nat.le_trans w (Nat.add_le_add_right (limit _ _) _)

theorem combined (p : Policy) (s n : Nat) (b : Nat → Nat)
    (ok : ∀ r, r < s → out off (p r) = false → cost off (p r) ≤ b r) :
    n * total (good p) s ≤ total b s + errors p s n := by
  have row : ∀ r, r<s → n*good p r ≤ b r + total (miss p r) n := by
    intro r l
    unfold good
    cases e : out off (p r) with
    | false =>
      rw [show bit (!false) = 1 from rfl,Nat.mul_one]
      exact Nat.le_trans (line p r n e) (Nat.add_le_add_right (ok r l e) _)
    | true => exact Nat.zero_le _
  have v := mono _ _ s row
  rw [factor,plus] at v
  exact v

theorem columns (a : Accurate p s n) : 3*errors p s n ≤ n*s := by
  unfold errors
  rw [exchange,← Ticks.factor]
  exact upper _ _ _ a.2.2

theorem goodWeight (a : Accurate p s n) :
    n*s + n*s ≤ 3*(n*total (good p) s) := by
  have z := Nat.mul_le_mul_left n a.2.1
  rw [← regroup,Residue.swap n 2,Nat.mul_succ,Nat.mul_one,← regroup n 3,Nat.mul_comm n 3,regroup] at z
  exact z

theorem expected (a : Accurate p s n) : n*s ≤ 3 * charges p s := by
  have z : n * total (good p) s ≤ charges p s + errors p s n :=
    combined p s n _ (fun _ _ _ => Nat.le_refl _)
  have u := Nat.le_trans (goodWeight a) (Nat.mul_le_mul_left 3 z)
  rw [Nat.mul_add] at u
  have w := Nat.le_trans u (Nat.add_le_add_left (columns a) _)
  exact Nat.le_of_not_lt (fun lt => Nat.not_le_of_lt (Nat.add_lt_add_right lt _) w)

theorem half (a : Accurate p s n) (h : Hard p s q) : n ≤ q+q := by
  have v : ∀ r, r < s → out off (p r) = false → cost off (p r) ≤ q*good p r := by
    intro r l e
    unfold good
    rw [e,show bit (!false) = 1 from rfl,Nat.mul_one]
    exact h r l off
  have z := combined p s n _ v
  rw [factor] at z
  have e := columns a
  have w := Nat.le_trans (Nat.add_le_add e e) (goodWeight a)
  rw [← Nat.mul_add] at w
  have u := Nat.le_of_mul_le_mul_left w (by decide : 0 < 3)
  have y := Nat.le_trans u z
  have small : errors p s n ≤ q * total (good p) s :=
    Nat.le_of_not_lt (fun lt => Nat.not_le_of_lt (Nat.add_lt_add_right lt _) y)
  have b := Nat.le_trans z (Nat.add_le_add_left small _)
  rw [← distribute] at b
  have pos : 0 < total (good p) s := by
    apply Nat.lt_of_not_ge
    intro no
    have low := a.2.1
    rw [Nat.eq_zero_of_le_zero no,Nat.mul_zero] at low
    exact Nat.not_le_of_lt (Nat.mul_pos (by decide) a.1) low
  exact Nat.le_of_not_lt (fun lt => Nat.not_le_of_lt (Nat.mul_lt_mul_of_pos_right lt pos) b)

theorem converse (a : Accurate p s n) (h : Hard p s q) :
    n ≤ q+q ∧ n*s ≤ 3 * charges p s :=
  ⟨half a h,expected a⟩

end NyeStack.ProbeBounds
