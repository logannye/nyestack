-- Exhaustive case splits keep generated matchers independent of choice.
set_option backward.match.sparseCases false

namespace SystemOne

def eligible (current revision : Nat) (authorized vacant : Bool)
    (winner checked : Nat) (risk fit : Option Nat) : Bool :=
  match risk, fit with
  | some r, some f =>
      authorized && vacant && decide (0 < current) && (revision == current) &&
      decide (winner ≤ 1) && (checked == winner) &&
      decide (r ≤ 1000) && decide (9000 ≤ f) && decide (f ≤ 10000)
  | _, _ => false

theorem eligible_exact (current revision : Nat) (authorized vacant : Bool)
    (winner checked : Nat) (risk fit : Option Nat) :
    eligible current revision authorized vacant winner checked risk fit = true ↔
    authorized = true ∧ vacant = true ∧ 0 < current ∧ revision = current ∧
    winner ≤ 1 ∧ checked = winner ∧
    ∃ r f, risk = some r ∧ fit = some f ∧ r ≤ 1000 ∧ 9000 ≤ f ∧ f ≤ 10000 := by
  letI : LawfulBEq Nat := { rfl := Nat.beq_refl _, eq_of_beq := Nat.eq_of_beq_eq_true }
  cases risk <;> cases fit <;> simp [eligible, and_assoc]

example : eligible 1 1 true true 0 0 (some 1000) (some 9000) = true := by decide

end SystemOne
#print axioms SystemOne.eligible_exact
