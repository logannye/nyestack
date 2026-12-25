import Std

namespace States

abbrev Diag := Rat × Rat × Rat

def normalized (u : Diag) : Prop :=
  0 ≤ u.1 ∧ 0 ≤ u.2.1 ∧ 0 ≤ u.2.2 ∧ u.1 + u.2.1 + u.2.2 = 1

def diff (x y : Rat) := max (x - y) (y - x)

def dist (u v : Diag) :=
  (diff u.1 v.1 + diff u.2.1 v.2.1 + diff u.2.2 v.2.2) * (1/2)

def a : Diag := ({num := 1}, {num := 0}, {num := 0})
def b : Diag := (1/2, 1/2, 0)
def plus (x : Rat) : Diag := (1/2 - x, x, 1/2)
def minus (x : Rat) : Diag := (x, 1/2 - x, 1/2)

theorem readings (x : Rat) (h : 0 ≤ x ∧ x ≤ 1/2) :
    normalized a ∧ normalized b ∧ normalized (plus x) ∧ normalized (minus x) ∧
    dist a b = 1/2 ∧ dist b (plus x) = 1/2 ∧ dist b (minus x) = 1/2 ∧
    dist a (plus x) = 1/2 + x ∧ dist a (minus x) = 1 - x := by
  have initial : a = (1, 0, 0) := rfl
  simp only [normalized, dist, diff, initial, b, plus, minus]
  grind

theorem separated (x : Nat → Rat) (box : ∀ n, 0 ≤ x n ∧ x n ≤ 1/2)
    (mono : ∀ n, 0 ≤ x (n+1) - x n) (second : x 2 = 17/64) (k : Nat) :
    dist a (minus (x (2+k))) + 1/32 ≤ dist a (plus (x (2+k))) := by
  have bound : 17/64 ≤ x (2+k) := by
    induction k with
    | zero => rw [Nat.add_zero, second]; exact Rat.le_refl
    | succ k ih =>
      have h := mono (2+k)
      rw [← Nat.add_assoc]
      grind
  have h := readings _ (box (2+k))
  grind

end States
#print axioms States.readings
#print axioms States.separated
