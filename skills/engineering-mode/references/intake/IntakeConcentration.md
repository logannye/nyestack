# IntakeConcentration

```lean
import Mathlib.Probability.Moments.SubGaussian

/-!
# Finite-class deviations and randomized decisions

The independent dimension is the sample index. The hypotheses may share
all of the data. The uniform estimate is valid before any selection,
including randomized selection on the same probability space.
-/

open MeasureTheory ProbabilityTheory
open scoped NNReal

namespace NyeStack.Intake

variable {Ω Z H : Type*} [MeasurableSpace Ω] [MeasurableSpace Z] {n : ℕ}

/-- Different tests may have different thresholds and different variance proxies.
Only the variables within a fixed test must be mutually independent. -/
theorem finiteSubgaussian [Fintype H] (μ : Measure Ω) [IsProbabilityMeasure μ]
    (X : H → Fin n → Ω → ℝ) (c : H → Fin n → ℝ≥0) (t : H → ℝ)
    (hind : ∀ h, iIndepFun (X h) μ)
    (hmgf : ∀ h i, HasSubgaussianMGF (X h i) (c h i) μ)
    (ht : ∀ h, 0 ≤ t h) :
    μ.real {ω | ∃ h, t h ≤ ∑ i, X h i ω} ≤
      ∑ h, Real.exp (-(t h) ^ 2 / (2 * ∑ i, c h i)) := by
  let bad : H → Set Ω := fun h => {ω | t h ≤ ∑ i, X h i ω}
  calc
    _ ≤ μ.real (⋃ h, bad h) := by
      refine measureReal_mono ?_ (measure_ne_top μ _)
      rintro ω ⟨h, hw⟩
      exact Set.mem_iUnion.mpr ⟨h, hw⟩
    _ ≤ ∑ h, μ.real (bad h) := measureReal_iUnion_fintype_le bad
    _ ≤ _ := by
      refine Finset.sum_le_sum fun h _ => ?_
      exact HasSubgaussianMGF.measure_sum_ge_le_of_iIndepFun (hind h)
        (s := Finset.univ) (c := c h) (fun i _ => hmgf h i) (ht h)

/-- Empirical value of a real score on the n observed inputs. -/
noncomputable def sampleMean (X : Fin n → Ω → Z) (f : Z → ℝ) (ω : Ω) : ℝ :=
  (∑ i, f (X i ω)) / n

/-- One-sided uniform generalization. Each population loss is evaluated on
the common law ν. No independence between predictors is assumed. -/
theorem finiteGeneralization [Fintype H] (μ : Measure Ω) [IsProbabilityMeasure μ]
    (ν : Measure Z) {X : Fin n → Ω → Z} (hn : 0 < n) (hind : iIndepFun X μ)
    (hlaw : ∀ i, HasLaw (X i) ν μ) (loss : H → Z → ℝ)
    (hm : ∀ h, Measurable (loss h)) {a b ε : ℝ} (hab : a < b)
    (hb : ∀ h z, loss h z ∈ Set.Icc a b) (hε : 0 ≤ ε) :
    μ.real {ω | ∃ h, sampleMean X (loss h) ω + ε ≤ ∫ z, loss h z ∂ν} ≤
      Fintype.card H * Real.exp (-2 * n * ε ^ 2 / (b - a) ^ 2) := by
  have hn' : 0 < (n : ℝ) := by exact_mod_cast hn
  have hw : 0 < b - a := sub_pos.mpr hab
  let D : H → Fin n → Ω → ℝ := fun h i ω => (∫ z, loss h z ∂ν) - loss h (X i ω)
  let c : ℝ≥0 := (‖b - a‖₊ / 2) ^ 2
  have hi : ∀ h, iIndepFun (D h) μ := fun h =>
    hind.comp (fun _ z => (∫ x, loss h x ∂ν) - loss h z) (fun _ => measurable_const.sub (hm h))
  have hg : ∀ h i, HasSubgaussianMGF (D h i) c μ := by
    intro h i
    have sg := hasSubgaussianMGF_of_mem_Icc ((hm h).comp_aemeasurable (hlaw i).aemeasurable)
      (ae_of_all _ fun ω => hb h (X i ω))
    refine sg.neg.congr (ae_of_all _ fun ω => ?_)
    change -(loss h (X i ω) - ∫ w, (loss h ∘ X i) w ∂μ) = (∫ z, loss h z ∂ν) - loss h (X i ω)
    rw [(hlaw i).integral_comp (hm h).aestronglyMeasurable, neg_sub]
  have hu := finiteSubgaussian μ D (fun _ _ => c) (fun _ => n * ε) hi hg
    (fun _ => mul_nonneg hn'.le hε)
  refine le_trans (measureReal_mono ?_) (hu.trans_eq ?_)
  · rintro ω ⟨h, hω⟩
    refine ⟨h, ?_⟩
    have hsum := (div_le_iff₀ hn').mp (le_sub_iff_add_le.mpr hω)
    simp only [D, Finset.sum_sub_distrib, Finset.sum_const, Finset.card_univ,
      Fintype.card_fin, nsmul_eq_mul]
    linarith only [hsum]
  · simp only [c, Finset.sum_const, Finset.card_univ, Fintype.card_fin, nsmul_eq_mul,
      NNReal.coe_mul, NNReal.coe_pow, NNReal.coe_natCast, NNReal.coe_div, NNReal.coe_ofNat,
      coe_nnNorm, Real.norm_eq_abs, abs_of_pos hw]
    congr 2
    field_simp

/-- A learner can select after observing the sample and additional randomness.
For an arbitrary selector the estimate is on outer measure. -/
theorem selectedGeneralization [Fintype H] (μ : Measure Ω) [IsProbabilityMeasure μ]
    (ν : Measure Z) {X : Fin n → Ω → Z} (hn : 0 < n) (hind : iIndepFun X μ)
    (hlaw : ∀ i, HasLaw (X i) ν μ) (loss : H → Z → ℝ)
    (hm : ∀ h, Measurable (loss h)) {a b ε : ℝ} (hab : a < b)
    (hb : ∀ h z, loss h z ∈ Set.Icc a b) (hε : 0 ≤ ε) (choose : Ω → H) :
    μ.real {ω | sampleMean X (loss (choose ω)) ω + ε ≤ ∫ z, loss (choose ω) z ∂ν} ≤
      Fintype.card H * Real.exp (-2 * n * ε ^ 2 / (b - a) ^ 2) := by
  refine (measureReal_mono ?_).trans (finiteGeneralization μ ν hn hind hlaw loss hm hab hb hε)
  exact fun ω hω => ⟨choose ω, hω⟩

/-- If a randomized decision succeeds on a measurable set of seeds of mass
at least 1/2 + ε, a majority of independent runs fails with exponentially
small probability. Every tie counts as a failure. -/
theorem majorityAmplification (μ : Measure Ω) [IsProbabilityMeasure μ]
    (ν : Measure Z) {X : Fin n → Ω → Z} (hn : 0 < n) (hind : iIndepFun X μ)
    (hlaw : ∀ i, HasLaw (X i) ν μ) {s : Set Z} (hs : MeasurableSet s) {ε : ℝ}
    (hε : 0 ≤ ε) (hadv : 1 / 2 + ε ≤ ν.real s) :
    μ.real {ω | sampleMean X (s.indicator 1) ω ≤ 1 / 2} ≤ Real.exp (-2 * n * ε ^ 2) := by
  have hm : Measurable (s.indicator (1 : Z → ℝ)) := measurable_const.indicator hs
  have hb : ∀ z, s.indicator (1 : Z → ℝ) z ∈ Set.Icc (0 : ℝ) 1 := by
    intro z
    by_cases hz : z ∈ s <;> simp [hz]
  have hu := selectedGeneralization μ ν hn hind hlaw (fun _ : Unit => s.indicator 1)
    (fun _ => hm) zero_lt_one (fun _ => hb) hε (fun _ => ())
  refine le_trans (measureReal_mono ?_) (hu.trans_eq ?_)
  · intro ω hω
    change sampleMean X (s.indicator 1) ω + ε ≤ ∫ z, s.indicator (1 : Z → ℝ) z ∂ν
    rw [integral_indicator_one hs]
    exact (add_le_add_left hω ε).trans hadv
  · simp

end NyeStack.Intake
```
