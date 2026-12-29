# Finite adjustment from countable strata

Each normalized finite law defines a probability measure as a sum of weighted point masses. Both formulas use the same units, population and outcome horizon. The finite statement keeps its original pointwise consistency, exchangeability and positive mass for every arm and stratum.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Adjustment
import Conditioning

open MeasureTheory Set NyeStack.Conditioning NyeStack.Adjustment
open scoped ENNReal

namespace NyeStack.FiniteClient
noncomputable section

variable {U V : Type*} [Fintype U] [Fintype V] [DecidableEq V]
  (P : Law U) (X : U → V) (A : U → Bool)

section Lift
variable [MeasurableSpace U] [MeasurableSingletonClass U]

def measure : Measure U :=
  Measure.sum fun i => ENNReal.ofReal (P.p i) • Measure.dirac i

omit [MeasurableSingletonClass U] in
theorem law : IsProbabilityMeasure (measure P) := by
  constructor
  rw [measure, Measure.sum_apply _ MeasurableSet.univ, tsum_fintype]
  simp only [smul_apply, Measure.dirac_apply_of_mem (mem_univ _), smul_eq_mul, mul_one]
  rw [← ENNReal.ofReal_sum_of_nonneg (fun i _ => P.positive i), P.total, ENNReal.ofReal_one]

theorem finite (f : U → ℝ) : Integrable f (measure P) := by
  rw [measure, Measure.sum_fintype, integrable_finsetSum_measure]
  exact fun _ _ => (integrable_dirac (by simp)).smul_measure ENNReal.ofReal_ne_top

theorem read (f : U → ℝ) : (∫ i, f i ∂measure P) = ∑ i, P.p i * f i := by
  rw [measure, Measure.sum_fintype, integral_finsetSum_measure]
  · simp [integral_smul_measure, integral_dirac, ENNReal.toReal_ofReal (P.positive _)]
  · exact fun _ _ => (integrable_dirac (by simp)).smul_measure ENNReal.ofReal_ne_top

omit [Fintype V]

theorem col (f : U → ℝ) (z : V) :
    (∫ i in stratum X z, f i ∂measure P) = moment P X f z := by
  rw [← integral_indicator (Set.toFinite _).measurableSet, read, moment]
  refine Finset.sum_congr rfl fun i _ => ?_
  by_cases h : X i = z <;> simp [indicator, stratum, h]

theorem row (f : U → ℝ) (z : V) (a : Bool) :
    (∫ i in cell X A z a, f i ∂measure P) = arm P X A f a z := by
  rw [← integral_indicator (Set.toFinite _).measurableSet, read, arm]
  simp [indicator, cell, stratum]

theorem colMass (z : V) : (measure P).real (stratum X z) = moment P X 1 z := by
  simpa using col P X 1 z

theorem rowMass (z : V) (a : Bool) : (measure P).real (cell X A z a) = arm P X A 1 a z := by
  simpa using row P X A 1 z a

end Lift

/-- Recover the earlier finite law exactly, including its pointwise consistency
    and stronger overlap hypotheses, with no external measurable structure. -/
theorem recover {Y : Bool → U → ℝ} {seen : U → ℝ}
    (consistency : ∀ i, seen i = Y (A i) i)
    (exchange : Exchangeable P X A Y)
    (overlap : ∀ a v, 0 < arm P X A 1 a v) :
    ∑ i, P.p i * (Y true i - Y false i) =
      ∑ v, moment P X 1 v * (arm P X A seen true v / arm P X A 1 true v -
        arm P X A seen false v / arm P X A 1 false v) := by
  let : MeasurableSpace U := ⊤
  let : MeasurableSingletonClass U := ⟨fun _ => trivial⟩
  let := law P
  have ex : MeanExchangeable (measure P) X A Y := by
    intro a z
    rw [row, colMass, col, rowMass]
    exact exchange a z id
  have pos : Overlap (measure P) X A := by
    intro z _ a
    rw [rowMass]
    exact overlap _ _
  have rhs := (Adjustment.adjustment (seen := seen) (fun _ => (Set.toFinite _).measurableSet)
    (measurable_of_finite A) (fun a => finite P (Y a))
    (ae_of_all _ consistency) ex pos).2.2
  simpa only [read, tsum_fintype, contrast, armMean, colMass, rowMass, row] using rhs

/-- Both routes agree under the same fair assignment rule. Reporting a zero
    response for both arms breaks consistency, even with overlap and exchangeability. -/
theorem sameCoin :
    let X := fun _ : Bool => ()
    let A := id (α := Bool)
    let Y := fun (a : Bool) (_ : Bool) => bit a
    let adjusted := fun (seen : Bool → ℝ) =>
      ∑ z, moment coin X 1 z * (arm coin X A seen true z / arm coin X A 1 true z -
        arm coin X A seen false z / arm coin X A 1 false z)
    Exchangeable coin X A Y ∧ (∀ a z, 0 < arm coin X A 1 a z) ∧
    adjusted bit = 1 ∧ adjusted (fun _ => 0) = 0 ∧ ¬ (∀ i, (0 : ℝ) = Y (A i) i) := by
  intro X A Y adjusted
  have ex : Exchangeable coin X A Y := by
    intro a z g
    cases a <;> norm_num [X, A, Y, moment, arm, coin] <;> ring
  have pos : ∀ a z, 0 < arm coin X A 1 a z := by
    intro a z
    cases a <;> norm_num [X, A, arm, coin]
  have mapped := recover coin X A (seen := bit) (fun _ => rfl) ex pos
  have direct := Conditioning.adjustment coin X A (seen := bit) (fun _ => rfl) ex pos
  refine ⟨ex,pos,mapped.symm.trans ?_,?_,?_⟩
  · rw [direct]
    norm_num [X, A, arm, coin, moment, bit]
  · norm_num [adjusted, arm]
  · intro inconsistent
    exact zero_ne_one (inconsistent true)


end
end NyeStack.FiniteClient
```
