# IntakeRecovery

```lean
import IntakeChannel
import LeanPool.LeanInfoTheory.Shannon.SemanticBridge.Sufficiency.KL
import Mathlib.Probability.ProbabilityMassFunction.Constructions

open MeasureTheory ProbabilityTheory LeanInfoTheory.Shannon
open scoped ENNReal

namespace NyeStack.Intake.Mass

variable {Θ X Y : Type*}

/-- One representative parameter per attainable observation suffices, even for an
uncountable parameter space. The mixing law need only cover the observation supports. -/
theorem exists_cover [Finite X] [Nonempty Θ] (model : Θ → PMF X) :
    ∃ π : PMF Θ, ∀ t, (model t).support ⊆ (π.bind model).support := by
  classical
  let U := {x : X // ∃ t, x ∈ (model t).support}
  have : Nonempty U := by
    let a := Classical.arbitrary Θ
    obtain ⟨x, hx⟩ := (model a).support_nonempty
    exact ⟨x, a, hx⟩
  let := Fintype.ofFinite U
  let rep : U → Θ := fun x => Classical.choose x.property
  have card : (Fintype.card U : ℝ≥0∞) ≠ 0 := by exact_mod_cast Fintype.card_ne_zero
  let prior : PMF U := PMF.ofFintype (fun _ => (Fintype.card U : ℝ≥0∞)⁻¹) (by
    rw [Finset.sum_const, Finset.card_univ, nsmul_eq_mul, ENNReal.mul_inv_cancel card (by simp)])
  refine ⟨prior.map rep, fun t x hx => ?_⟩
  let u : U := ⟨x, t, hx⟩
  apply (PMF.mem_support_bind_iff _ _ _).mpr
  refine ⟨rep u, ?_, Classical.choose_spec u.property⟩
  rw [PMF.support_map]
  refine ⟨u, ?_, rfl⟩
  change (Fintype.card U : ℝ≥0∞)⁻¹ ≠ 0
  simp

theorem rowOfJoint (p : PMF X) (W : X → PMF Y) (R : Y → PMF X)
    (h : PMF.channelJoint (p.bind W) R = (PMF.channelJoint p W).map Prod.swap) :
    (p.bind W).bind R = p := by
  rw [← PMF.channelJoint_map_snd, h, PMF.map_comp]
  exact PMF.channelJoint_map_fst _ _

theorem recover_rows (model : Θ → PMF X) (W : X → PMF Y)
    (h : IsSufficientChannel model W) :
    ∃ R : Y → PMF X, ∀ t, ((model t).bind W).bind R = model t := by
  obtain ⟨R, hR⟩ := h
  exact ⟨R, fun t => rowOfJoint (model t) W R (hR t)⟩

variable [Finite X] [Finite Y] [MeasurableSpace X] [MeasurableSpace Y]
    [MeasurableSingletonClass X] [MeasurableSingletonClass Y]

/-- A common decoder on the marginals recovers every mixture as well. -/
theorem coveredKL (model : Θ → PMF X) (W : X → PMF Y) (R : Y → PMF X)
    (h : ∀ t, ((model t).bind W).bind R = model t) (π : PMF Θ) (t : Θ) :
    InformationTheory.klDiv ((model t).bind W).toMeasure ((π.bind model).bind W).toMeasure =
      InformationTheory.klDiv (model t).toMeasure (π.bind model).toMeasure := by
  have qrec : ((π.bind model).bind W).bind R = π.bind model := by
    rw [PMF.bind_bind π, PMF.bind_bind π]
    exact congrArg (PMF.bind π) (funext h)
  refine le_antisymm (klDiv_channel_le _ _ _) ?_
  have rev := klDiv_channel_le ((model t).bind W) ((π.bind model).bind W) R
  rwa [h t, qrec] at rev

/-- Use one common reference mixture instead of comparing all pairs of parameters. -/
theorem sufficient_iff_covered_kl (model : Θ → PMF X) (W : X → PMF Y) (π : PMF Θ)
    (cover : ∀ t, (model t).support ⊆ (π.bind model).support) :
    IsSufficientChannel model W ↔ ∀ t,
      InformationTheory.klDiv ((model t).bind W).toMeasure ((π.bind model).bind W).toMeasure =
        InformationTheory.klDiv (model t).toMeasure (π.bind model).toMeasure := by
  constructor
  · intro hs
    obtain ⟨R, h⟩ := recover_rows model W hs
    exact coveredKL model W R h π
  · intro h
    let := Fintype.ofFinite X
    exact (isSufficientChannel_iff_exists_common_posterior model W).mpr
      ⟨channelPosterior (π.bind model) W, fun t =>
        (klDiv_channel_eq_iff_posterior_eq_on_support (model t) (π.bind model) W
          (cover t)).mp (h t)⟩

/-- An existential equivalence. A decoder for the joint laws can differ from the
decoder witnessing recovery of each marginal law. -/
theorem sufficient_iff_recovered (model : Θ → PMF X) (W : X → PMF Y) :
    IsSufficientChannel model W ↔ ∃ R : Y → PMF X, ∀ t, ((model t).bind W).bind R = model t := by
  refine ⟨recover_rows model W, ?_⟩
  rintro ⟨R, h⟩
  cases isEmpty_or_nonempty Θ with
  | inl hΘ => exact ⟨R, fun t => isEmptyElim t⟩
  | inr hΘ =>
    obtain ⟨π, cover⟩ := exists_cover model
    exact (sufficient_iff_covered_kl model W π cover).mpr (coveredKL model W R h π)

theorem sufficient_iff_kernel [MeasurableSpace Θ] [Countable Θ] [MeasurableSingletonClass Θ]
    (model : Θ → PMF X) (W : X → PMF Y) :
    IsSufficientChannel model W ↔ ∃ R : Kernel Y X, IsMarkovKernel R ∧
      R ∘ₖ (kernel W ∘ₖ kernel model) = kernel model :=
  (sufficient_iff_recovered model W).trans (hasRecovery_iff model W).symm

open InformationTheory in
/-- Without coverage, equality against a single mixture can hold at every parameter
without sufficiency. The omitted row has infinite divergence from the reference. -/
theorem uncovered :
    ∃ (model W : Bool → PMF Bool) (π : PMF Bool),
      (∀ t, klDiv ((model t).bind W).toMeasure ((π.bind model).bind W).toMeasure =
        klDiv (model t).toMeasure (π.bind model).toMeasure) ∧
      ¬IsSufficientChannel model W := by
  let W := channels.symm ⟨Experiment.blend, inferInstance⟩
  have e : kernel W = Experiment.blend :=
    congrArg Subtype.val (channels.apply_symm_apply ⟨Experiment.blend, inferInstance⟩)
  refine ⟨PMF.pure, W, PMF.pure false, ?_, ?_⟩
  · intro t
    have row (x : Bool) : (W x).toMeasure = Experiment.blend x :=
      congrArg (fun K : Kernel Bool Bool => K x) e
    simp only [PMF.pure_bind, PMF.toMeasure_pure, row]
    cases t
    · simp only [klDiv_self]
    · exact Experiment.infiniteAgreement.2.1
  · intro hs
    obtain ⟨R, _, hR⟩ := (sufficient_iff_kernel PMF.pure W).mp hs
    rw [e, pure, Kernel.comp_id] at hR
    exact Experiment.infiniteAgreement.2.2 R hR

section Receiving

universe u v

theorem asChannel {S T : Type*} [MeasurableSpace S] [Countable S]
    [MeasurableSingletonClass S] [MeasurableSpace T] (W : S → PMF T) :
    kernel W = pmfChannelKernel W := rfl

variable {Θ X Y : Type u} {A : Type v} [MeasurableSpace Θ] [MeasurableSpace X]
    [MeasurableSpace Y] [MeasurableSpace A] [Countable Θ] [MeasurableSingletonClass Θ]
    [MeasurableSingletonClass X] [MeasurableSingletonClass Y]

/-- The reference mixture need not coincide with the decision maker's prior. -/
theorem coveredRisks [Finite X] [Finite Y] (model : Θ → PMF X) (W : X → PMF Y) (π : PMF Θ)
    (cover : ∀ t, (model t).support ⊆ (π.bind model).support)
    (h : ∀ t, InformationTheory.klDiv ((model t).bind W).toMeasure ((π.bind model).bind W).toMeasure =
      InformationTheory.klDiv (model t).toMeasure (π.bind model).toMeasure)
    (ℓ : Θ → A → ℝ≥0∞) (ξ : Measure Θ) :
    bayesRisk ℓ (pmfChannelKernel model) ξ =
        bayesRisk ℓ (pmfChannelKernel (fun t => (model t).bind W)) ξ ∧
      minimaxRisk ℓ (pmfChannelKernel model) =
        minimaxRisk ℓ (pmfChannelKernel (fun t => (model t).bind W)) := by
  have hs := (sufficient_iff_covered_kl model W π cover).mpr h
  obtain ⟨R, hR⟩ := recover_rows model W hs
  exact preserved model W R hR ℓ ξ

/-- A finite Fisher–Neyman factorization also works when the target labels are
countably infinite. Only the source alphabet has to be finite. -/
theorem factorizedRisks [Finite X] [Nonempty X] [Countable Y]
    (model : Θ → PMF X) (T : X → Y) (g : Θ → Y → ℝ≥0∞) (h : X → ℝ≥0∞)
    (hg : ∀ t b, g t b ≠ ⊤) (hh : ∀ a, h a ≠ ⊤)
    (fact : ∀ t a, model t a = g t (T a) * h a) (ℓ : Θ → A → ℝ≥0∞) (π : Measure Θ) :
    bayesRisk ℓ (kernel model) π = bayesRisk ℓ (kernel (fun t => (model t).map T)) π ∧
      minimaxRisk ℓ (kernel model) = minimaxRisk ℓ (kernel (fun t => (model t).map T)) := by
  have hs := (isSufficientStatistic_iff_exists_fisherNeymanFactorization model T).mpr
    ⟨g, h, hg, hh, fact⟩
  obtain ⟨R, hR⟩ := recover_rows model (PMF.deterministicChannel T) hs
  exact preserved model (PMF.deterministicChannel T) R hR ℓ π

end Receiving

section Binary

variable {X Y : Type} [MeasurableSpace X] [MeasurableSpace Y]
    [MeasurableSingletonClass X] [MeasurableSingletonClass Y]

/-- Both rows are reconstructed by the very same decoder that reconstructs their
joint laws. The support inclusion is directional. -/
theorem binaryRecovery [Finite X] [Finite Y] (model : Bool → PMF X) (W : X → PMF Y)
    (support : (model false).support ⊆ (model true).support)
    (h : InformationTheory.klDiv ((model false).bind W).toMeasure ((model true).bind W).toMeasure =
      InformationTheory.klDiv (model false).toMeasure (model true).toMeasure) :
    ∃ R : Y → PMF X, ∀ b, PMF.channelJoint ((model b).bind W) R =
      (PMF.channelJoint (model b) W).map Prod.swap ∧ ((model b).bind W).bind R = model b := by
  obtain ⟨R, hf, ht⟩ :=
    (klDiv_channel_eq_iff_exists_common_recovery (model false) (model true) W support).mp h
  refine ⟨R, fun b => ?_⟩
  have hj : PMF.channelJoint ((model b).bind W) R =
      (PMF.channelJoint (model b) W).map Prod.swap := by
    cases b
    · exact hf
    · exact ht
  exact ⟨hj, rowOfJoint _ _ _ hj⟩

theorem binaryConsequences [Fintype X] [DecidableEq X] [Fintype Y] [DecidableEq Y]
    {A : Type*} [MeasurableSpace A] (model : Bool → PMF X) (W : X → PMF Y)
    (support : (model false).support ⊆ (model true).support)
    (h : InformationTheory.klDiv ((model false).bind W).toMeasure ((model true).bind W).toMeasure =
      InformationTheory.klDiv (model false).toMeasure (model true).toMeasure)
    (ℓ : Bool → A → ℝ≥0∞) (π : Measure Bool) :
    (bayesRisk ℓ (pmfChannelKernel model) π =
        bayesRisk ℓ (pmfChannelKernel (fun t => (model t).bind W)) π ∧
      minimaxRisk ℓ (pmfChannelKernel model) =
        minimaxRisk ℓ (pmfChannelKernel (fun t => (model t).bind W))) ∧
    Diagonal.umegaki (Diagonal.atoms ((model false).bind W).toMeasure)
        (Diagonal.atoms ((model true).bind W).toMeasure) =
      Diagonal.umegaki (Diagonal.atoms (model false).toMeasure)
        (Diagonal.atoms (model true).toMeasure) := by
  obtain ⟨R, hr⟩ := binaryRecovery model W support h
  exact preservedWithDivergence model W R (fun t => (hr t).2) ℓ π false true

end Binary
end NyeStack.Intake.Mass
```
