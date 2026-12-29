# IntakeTriangle

```lean
import IntakeConvex
import CyclePacking
import Mathlib.Algebra.BigOperators.Fin
import Mathlib.Tactic.FinCases

/-!
# Triangle packing in two domains

A row represents one edge and charges each endpoint once. The continuous
optimum is witnessed by rational vectors. The discrete optimum uses the
original closed-walk convention, with the last reading equal to the first.
-/

namespace NyeStack.Intake.Triangle

open LinearCertificate NyeStack.CyclePacking

/-- Rows correspond to edges 01, 12, and 20, respectively. -/
def edge (i j : Fin 3) : ℚ :=
  if i = 0 then (if j = 2 then 0 else 1)
  else if i = 1 then (if j = 0 then 0 else 1)
  else (if j = 1 then 0 else 1)

def continuous : Set ℝ := values edge (fun _ => 1) (fun _ => 1)

def discrete : Set ℝ :=
  {t | ∃ f, Loop 3 f ∧ (weight f 3 : ℝ) = t}

/-- Rationals certify the optimum over all feasible real weights. -/
theorem fractional : IsGreatest continuous (3 / 2) := by
  have hp : Feasible edge (fun _ => 1) (fun _ => 1 / 2) := by
    refine ⟨fun _ => by norm_num, fun i => ?_⟩
    rw [Fin.sum_univ_three]
    fin_cases i <;> norm_num [edge]
  have hd : Prices edge (fun _ => 1) (fun _ => 1 / 2) := by
    refine ⟨fun _ => by norm_num, fun j => ?_⟩
    rw [Fin.sum_univ_three]
    fin_cases j <;> norm_num [edge]
  have h := realOptimum hp hd (v := 3 / 2)
    (by norm_num [Fin.sum_univ_three]) (by norm_num [Fin.sum_univ_three])
  simpa [continuous] using h

/-- The bit-vector embedding preserves the objective and all three edge
constraints, including the one that crosses the end of the array. -/
theorem relaxation : discrete ⊆ continuous := by
  rintro _ ⟨f, h, rfl⟩
  have e₀ := h.1 0 (by decide)
  have e₁ := h.1 1 (by decide)
  have e₂ : bit (f 2) + bit (f 3) ≤ 1 := h.1 2 (by decide)
  rw [h.2, Nat.add_comm] at e₂
  refine ⟨fun j => (bit (f j.val) : ℝ), ⟨fun j => Nat.cast_nonneg _, ?_⟩, ?_⟩
  · intro i
    rw [Fin.sum_univ_three]
    fin_cases i <;> norm_num [edge]
    · exact_mod_cast e₀
    · exact_mod_cast e₁
    · exact_mod_cast e₂
  · rw [Fin.sum_univ_three]
    change (↑(1 : ℚ) : ℝ) * (bit (f 0) : ℝ) + ↑(1 : ℚ) * (bit (f 1) : ℝ) +
      ↑(1 : ℚ) * (bit (f 2) : ℝ) = ((bit (f 0) + (bit (f 1) + (bit (f 2) + 0)) : ℕ) : ℝ)
    simp [add_assoc]

/-- The optimum of the binary cycle is exactly one. -/
theorem integral : IsGreatest discrete 1 := by
  obtain ⟨⟨f, hf, eq⟩, upper⟩ := optimum 3 1 1 (by decide) rfl (by decide)
  constructor
  · exact ⟨f, hf, by rw [eq, Nat.cast_one]⟩
  · rintro _ ⟨g, hg, rfl⟩
    exact_mod_cast upper g hg

/-- The exact dual bound for the relaxation is not attainable by any bit vector. -/
theorem strictGap : discrete ⊆ continuous ∧ IsGreatest continuous (3 / 2) ∧
    IsGreatest discrete 1 ∧ (3 / 2 : ℝ) ∉ discrete := by
  refine ⟨relaxation, fractional, integral, fun h => ?_⟩
  exact (by norm_num : ¬ (3 / 2 : ℝ) ≤ 1) (integral.2 h)

end NyeStack.Intake.Triangle
```
