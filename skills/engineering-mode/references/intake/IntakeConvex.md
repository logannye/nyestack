# IntakeConvex

```lean
import Mathlib.Algebra.BigOperators.Field
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Rat.BigOperators
import Mathlib.Data.Rat.Cast.Order
import Mathlib.Basic.Real.Basic
import Mathlib.Order.Bounds.Defs
import Mathlib.Tactic.NormNum

/-!
# Exact prices for continuous linear optimization

Maximize cᵀx under x ≥ 0 and Ax ≤ b. Rows index resource constraints,
columns index activities. The data may be signed. Activities
and dual prices must be nonnegative.
-/

namespace NyeStack.Intake.LinearCertificate

variable {I J : Type*}

section Ordered

variable {R : Type*} [CommSemiring R] [PartialOrder R]

/-- Primal feasibility, including all sign conditions on the activities. -/
def Feasible [Fintype J] (A : I → J → R) (b : I → R) (x : J → R) : Prop :=
  (∀ j, 0 ≤ x j) ∧ ∀ i, ∑ j, A i j * x j ≤ b i

/-- A feasible system of prices pays for every activity. -/
def Prices [Fintype I] (A : I → J → R) (c : J → R) (y : I → R) : Prop :=
  (∀ i, 0 ≤ y i) ∧ ∀ j, c j ≤ ∑ i, A i j * y i

/-- Reordering a finite sum proves the bound, without a division or a
regularity assumption. Signed coefficients are allowed in an ordered ring. -/
theorem weak [Fintype I] [Fintype J] [IsOrderedRing R] {A : I → J → R} {b : I → R} {c : J → R}
    {x : J → R} {y : I → R} (hx : Feasible A b x) (hy : Prices A c y) :
    ∑ j, c j * x j ≤ ∑ i, b i * y i := by
  calc
    _ ≤ ∑ j, (∑ i, A i j * y i) * x j :=
      Finset.sum_le_sum fun j _ => mul_le_mul_of_nonneg_right (hy.2 j) (hx.1 j)
    _ = ∑ i, (∑ j, A i j * x j) * y i := by
      simp only [Finset.sum_mul]
      rw [Finset.sum_comm]
      exact Finset.sum_congr rfl fun i _ =>
        Finset.sum_congr rfl fun j _ => mul_right_comm _ _ _
    _ ≤ _ := Finset.sum_le_sum fun i _ => mul_le_mul_of_nonneg_right (hx.2 i) (hy.1 i)

end Ordered

section Rational

variable {A : I → J → ℚ} {b : I → ℚ} {c : J → ℚ} {x : J → ℚ} {y : I → ℚ}

/-- Exact embedding preserves primal feasibility. -/
theorem embedFeasible [Fintype J] (hx : Feasible A b x) :
    Feasible (fun i j => (A i j : ℝ)) (fun i => (b i : ℝ)) (fun j => (x j : ℝ)) := by
  refine ⟨fun j => Rat.cast_nonneg.mpr (hx.1 j), fun i => ?_⟩
  simpa only [Rat.cast_sum, Rat.cast_mul] using (Rat.cast_le (K := ℝ)).mpr (hx.2 i)

/-- Exact embedding preserves dual feasibility. -/
theorem embedPrices [Fintype I] (hy : Prices A c y) :
    Prices (fun i j => (A i j : ℝ)) (fun j => (c j : ℝ)) (fun i => (y i : ℝ)) := by
  refine ⟨fun i => Rat.cast_nonneg.mpr (hy.1 i), fun j => ?_⟩
  simpa only [Rat.cast_sum, Rat.cast_mul] using (Rat.cast_le (K := ℝ)).mpr (hy.2 j)

/-- A rational certificate bounds every feasible real point, including
irrational points. Only the input data and the witness need to be exact. -/
theorem realBound [Fintype I] [Fintype J] (hy : Prices A c y) {z : J → ℝ}
    (hz : Feasible (fun i j => (A i j : ℝ)) (fun i => (b i : ℝ)) z) :
    ∑ j, (c j : ℝ) * z j ≤ ((∑ i, b i * y i : ℚ) : ℝ) := by
  simp only [Rat.cast_sum, Rat.cast_mul]
  exact weak hz (embedPrices hy)

/-- Set of values attained by feasible real points. No closure is taken. -/
def values [Fintype J] (A : I → J → ℚ) (b : I → ℚ) (c : J → ℚ) : Set ℝ :=
  {v | ∃ z : J → ℝ, Feasible (fun i j => (A i j : ℝ)) (fun i => (b i : ℝ)) z ∧
    ∑ j, (c j : ℝ) * z j = v}

/-- Matching rational witnesses prove attainment and a global bound on the
same real problem. No existence of matching witnesses is asserted. -/
theorem realOptimum [Fintype I] [Fintype J] (hx : Feasible A b x) (hy : Prices A c y) {v : ℚ}
    (hp : ∑ j, c j * x j = v) (hd : ∑ i, b i * y i = v) :
    IsGreatest (values A b c) (v : ℝ) := by
  constructor
  · refine ⟨fun j => (x j : ℝ), embedFeasible hx, ?_⟩
    rw [← hp, Rat.cast_sum]
    simp only [Rat.cast_mul]
  · rintro _ ⟨z, hz, rfl⟩
    rw [← hd]
    exact realBound hy hz

end Rational

section Multiplicities

variable [DecidableEq I]

/-- A repeated row in a price list contributes once per occurrence.
The entries are integer before division by the common scale. -/
theorem listValue [Fintype I] (rows : List I) (f : I → ℤ) :
    ∑ i, f i * (rows.count i : ℤ) = (rows.map f).sum := by
  rw [Finset.sum_list_map_count]
  calc
    _ = ∑ i ∈ rows.toFinset, f i * (rows.count i : ℤ) := by
      symm
      refine Finset.sum_subset (Finset.subset_univ _) fun i _ hi => ?_
      have h : i ∉ rows := fun e => hi (List.mem_toFinset.mpr e)
      rw [List.count_eq_zero_of_not_mem h, Nat.cast_zero, mul_zero]
    _ = _ := Finset.sum_congr rfl fun i _ => by rw [nsmul_eq_mul, mul_comm]

/-- The positive scale is explicit at the point where division is needed. -/
theorem pricesFromList [Fintype I] {A : I → J → ℤ} {c : J → ℤ} (rows : List I) {d : ℕ}
    (hd : 0 < d) (h : ∀ j, (d : ℤ) * c j ≤ (rows.map fun i => A i j).sum) :
    Prices (fun i j => (A i j : ℚ)) (fun j => (c j : ℚ))
      (fun i => (rows.count i : ℚ) / d) := by
  have hd' : 0 < (d : ℚ) := by exact_mod_cast hd
  refine ⟨fun i => div_nonneg (Nat.cast_nonneg _) hd'.le, fun j => ?_⟩
  simp only [← mul_div_assoc, ← Finset.sum_div]
  rw [le_div_iff₀ hd', mul_comm]
  have e := h j
  rw [← listValue] at e
  exact_mod_cast e

/-- An integer list certificate can be used without trusting a conversion
to floating-point prices or requiring a real solver. -/
theorem listBound [Fintype I] [Fintype J] {A : I → J → ℤ} {b : I → ℤ} {c : J → ℤ} (rows : List I) {d : ℕ}
    (hd : 0 < d) (h : ∀ j, (d : ℤ) * c j ≤ (rows.map fun i => A i j).sum)
    {z : J → ℝ} (hz : Feasible (fun i j => (A i j : ℝ)) (fun i => (b i : ℝ)) z) :
    ∑ j, (c j : ℝ) * z j ≤ ((rows.map b).sum : ℝ) / d := by
  have hp := embedPrices (pricesFromList (A := A) (c := c) rows hd h)
  simp only [Rat.cast_intCast, Rat.cast_div, Rat.cast_natCast] at hp
  have bound := weak hz hp
  rw [← listValue]
  simp only [Int.cast_sum, Int.cast_mul, Int.cast_natCast, Finset.sum_div, mul_div_assoc]
  exact bound

end Multiplicities

/-- At zero scale the empty list passes the scaled column inequalities,
although the original problem admits a positive reward at zero cost. -/
theorem zeroScale :
    let A : Unit → Unit → ℤ := fun _ _ => 0
    let b : Unit → ℤ := fun _ => 0
    let c : Unit → ℤ := fun _ => 1
    let rows : List Unit := []
    (∀ j, (0 : ℤ) * c j ≤ (rows.map fun i => A i j).sum) ∧
      Feasible (fun i j => (A i j : ℝ)) (fun i => (b i : ℝ)) (fun _ => 1) ∧
      ((rows.map b).sum : ℝ) / 0 < ∑ j, (c j : ℝ) * 1 := by
  simp [Feasible]

end NyeStack.Intake.LinearCertificate
```
