# IntakeReusedSeed

```lean
import IntakeConcentration
import Mathlib.Probability.Distributions.Bernoulli

open MeasureTheory ProbabilityTheory

namespace NyeStack.Intake

/-- A randomized predicate with per-run success at least 3/4.
An even number of runs is allowed. -/
theorem threeQuarterMajority {Ω Z : Type*} [MeasurableSpace Ω] [MeasurableSpace Z]
    (μ : Measure Ω) [IsProbabilityMeasure μ] (ν : Measure Z) {n : ℕ}
    {X : Fin n → Ω → Z} (hn : 0 < n) (hind : iIndepFun X μ)
    (hlaw : ∀ i, HasLaw (X i) ν μ) {s : Set Z} (hs : MeasurableSet s)
    (hgood : 3 / 4 ≤ ν.real s) :
    μ.real {ω | sampleMean X (s.indicator 1) ω ≤ 1 / 2} ≤ Real.exp (-(n : ℝ) / 8) := by
  have h := majorityAmplification μ ν hn hind hlaw hs
    (show (0 : ℝ) ≤ 1 / 4 by norm_num) (by linarith only [hgood])
  rwa [show -2 * (n : ℝ) * (1 / 4) ^ 2 = -(n : ℝ) / 8 by ring] at h

namespace ReusedSeed

noncomputable def fair : Measure Bool :=
  bernoulliMeasure true false ⟨1 / 2, by constructor <;> norm_num⟩

def draws (_ : Fin 4) : Bool → Bool := id

noncomputable def loss (h z : Bool) : ℝ := if z = h then 0 else 1

theorem sameLaw (i : Fin 4) : HasLaw (draws i) fair fair :=
  ⟨measurable_id.aemeasurable, Measure.map_id⟩

theorem fairRisk (h : Bool) : ∫ z, loss h z ∂fair = 1 / 2 := by
  unfold fair
  rw [integral_bernoulliMeasure]
  cases h <;> norm_num [loss]

/-- Each trial has the right marginal. Reusing one fair bit lets a fitted
predictor attain zero empirical loss and population loss 1/2 on every run.
The proposed independent-sample upper bound is strictly below one. -/
theorem failedBound :
    2 * Real.exp (-2) <
      fair.real {ω | sampleMean draws (loss ω) ω + 1 / 2 ≤ ∫ z, loss ω z ∂fair} := by
  have : IsProbabilityMeasure fair := by
    unfold fair
    infer_instance
  have he : {ω | sampleMean draws (loss ω) ω + 1 / 2 ≤ ∫ z, loss ω z ∂fair} = Set.univ := by
    apply Set.eq_univ_of_forall
    intro ω
    change sampleMean draws (loss ω) ω + 1 / 2 ≤ ∫ z, loss ω z ∂fair
    rw [fairRisk]
    simp [sampleMean, draws, loss]
  rw [he, probReal_univ, Real.exp_neg, ← div_eq_mul_inv, div_lt_iff₀ (Real.exp_pos _)]
  linarith only [Real.add_one_le_exp 2]

/-- The other assumptions of the fitted risk theorem all hold. -/
theorem dependent : ¬ iIndepFun draws fair := by
  intro hi
  have : IsProbabilityMeasure fair := by
    unfold fair
    infer_instance
  have hb : ∀ h z, loss h z ∈ Set.Icc (0 : ℝ) 1 := by
    intro h z
    by_cases hz : z = h <;> simp [loss, hz]
  have hu := selectedGeneralization fair fair (by decide : 0 < 4) hi sameLaw loss
    (fun h => measurable_of_countable (loss h)) zero_lt_one hb
    (by norm_num : (0 : ℝ) ≤ 1 / 2) id
  apply (not_le.mpr failedBound)
  simpa only [id_eq, Fintype.card_bool, Nat.cast_ofNat, sub_zero, one_pow, div_one,
    show (-2 : ℝ) * 4 * (1 / 2) ^ 2 = -2 by norm_num] using hu

end ReusedSeed
end NyeStack.Intake
```
