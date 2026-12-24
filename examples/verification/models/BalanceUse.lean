import MassBox
/-! One tick is one half mass unit. All masks and the attaining
    three-cell vector are checked at the same scale. -/
namespace NyeStack.BalanceUse
set_option genInjectivity false
open MassBox

def vector (a b c : Nat) : V
  | 0 => a
  | 1 => b
  | _+2 => c
def p := vector 6 12 2
def lower := vector 2 11 2
def upper := vector 6 13 6
def worst := vector 2 13 5

def sel (a : Bool) (n : Nat) := if a then n else 0
def amount (v : V) (a b c : Bool) := 0+sel a (v 0)+sel b (v 1)+sel c (v 2)

theorem masks : Caps 3 p lower upper 4 := by
  intro m
  change amount p (m 0) (m 1) (m 2) ≤ amount lower (m 0) (m 1) (m 2) + 4 ∨
    amount p (m 0) (m 1) (m 2) + amount upper (!(m 0)) (!(m 1)) (!(m 2)) ≤ 20+4
  cases m 0 <;> cases m 1 <;> cases m 2 <;> decide

theorem feasible : Box 3 p lower upper worst := by
  refine ⟨rfl,?_⟩
  intro i h
  cases i with
  | zero => decide
  | succ i =>
    cases i with
    | zero => decide
    | succ i =>
      cases i with
      | zero => decide
      | succ i =>
        exact False.elim (Nat.not_lt_zero i
          (Nat.lt_of_succ_lt_succ (Nat.lt_of_succ_lt_succ (Nat.lt_of_succ_lt_succ h))))

theorem sharp :
    Box 3 p lower upper worst ∧ distance 3 p worst = 8 ∧
    ∀ x, Box 3 p lower upper x → distance 3 p x ≤ distance 3 p worst :=
  optimal masks worst feasible rfl

theorem infeasible :
    sum 3 upper = 25 ∧ sum 3 p = 20 ∧ ¬Box 3 p lower upper upper :=
  ⟨rfl,rfl,fun h => (show 20 ≠ 25 by decide) h.1⟩

end NyeStack.BalanceUse
