# IntakeChannel

```lean
import IntakeRisk
import Mathlib.Probability.ProbabilityMassFunction.Monad

open MeasureTheory ProbabilityTheory
open scoped ENNReal

noncomputable section

namespace NyeStack.Intake.Mass

universe u v

section Transport

variable {Θ X Y : Type*} [MeasurableSpace Θ] [MeasurableSpace X] [MeasurableSpace Y]
    [Countable Θ] [MeasurableSingletonClass Θ]
    [Countable X] [MeasurableSingletonClass X]

/-- The source has countably many measurable points. The output need not be countable. -/
def kernel {S T : Type*} [MeasurableSpace S] [MeasurableSpace T]
    [Countable S] [MeasurableSingletonClass S] (W : S → PMF T) : Kernel S T :=
  ⟨fun s => (W s).toMeasure, measurable_of_countable _⟩

instance markov (W : X → PMF Y) : IsMarkovKernel (kernel W) :=
  ⟨fun x => show IsProbabilityMeasure (W x).toMeasure by infer_instance⟩

theorem pure : kernel (PMF.pure : X → PMF X) = Kernel.id := by
  ext x : 1
  exact (PMF.toMeasure_pure x).trans (Kernel.id_apply x).symm

/-- The conversion preserves composition on each measurable event. -/
theorem bind (p : PMF X) (W : X → PMF Y) :
    (p.bind W).toMeasure = kernel W ∘ₘ p.toMeasure := by
  ext s hs
  rw [PMF.toMeasure_bind_apply _ _ _ hs, Measure.bind_apply hs (kernel W).aemeasurable,
    lintegral_countable']
  refine tsum_congr fun x => ?_
  rw [p.toMeasure_apply_singleton x (measurableSet_singleton x)]
  exact mul_comm _ _

theorem compose (model : Θ → PMF X) (W : X → PMF Y) :
    kernel (fun t => (model t).bind W) = kernel W ∘ₖ kernel model := by
  ext t : 1
  exact bind (model t) W

omit [Countable X] in
/-- Measurable singletons in the output let us recover point masses. -/
theorem faithful (p q : Θ → PMF X) : kernel p = kernel q ↔ ∀ t, p t = q t := by
  constructor
  · intro h t
    exact PMF.toMeasure_inj.mp (congrArg (fun k : Kernel Θ X => k t) h)
  · intro h
    exact congrArg kernel (funext h)

/-- On countable spaces with measurable singletons every Markov kernel has unique PMF rows.
The reverse direction requires a countable output space as well. -/
def channels : (Θ → PMF X) ≃ {K : Kernel Θ X // IsMarkovKernel K} where
  toFun p := ⟨kernel p, inferInstance⟩
  invFun k t := by
    let : IsMarkovKernel k.val := k.property
    exact (k.val t).toPMF
  left_inv p := by
    funext t
    exact PMF.toMeasure_toPMF (p t)
  right_inv k := by
    let : IsMarkovKernel k.val := k.property
    apply Subtype.ext
    ext t : 1
    exact Measure.toPMF_toMeasure (k.val t)

theorem recovery_iff [Countable Y] [MeasurableSingletonClass Y]
    (model : Θ → PMF X) (W : X → PMF Y) (R : Y → PMF X) :
    kernel R ∘ₖ (kernel W ∘ₖ kernel model) = kernel model ↔
      ∀ t, ((model t).bind W).bind R = model t := by
  rw [← compose, ← compose, faithful]

/-- A common decoder can be transported in either direction, without changing the
family or allowing a separate decoder for each parameter. -/
theorem hasRecovery_iff [Countable Y] [MeasurableSingletonClass Y]
    (model : Θ → PMF X) (W : X → PMF Y) :
    (∃ R : Kernel Y X, IsMarkovKernel R ∧ R ∘ₖ (kernel W ∘ₖ kernel model) = kernel model) ↔
      ∃ r : Y → PMF X, ∀ t, ((model t).bind W).bind r = model t := by
  constructor
  · rintro ⟨R, hR, h⟩
    let r := channels.symm ⟨R, hR⟩
    have e : kernel r = R :=
      congrArg Subtype.val (channels.apply_symm_apply ⟨R, hR⟩)
    refine ⟨r, (recovery_iff model W r).mp ?_⟩
    rwa [e]
  · rintro ⟨r, h⟩
    exact ⟨kernel r, inferInstance, (recovery_iff model W r).mpr h⟩

end Transport

section Decisions

variable {Θ X Y : Type u} {A : Type v} [MeasurableSpace Θ] [MeasurableSpace X]
    [MeasurableSpace Y] [MeasurableSpace A] [Countable Θ] [MeasurableSingletonClass Θ]
    [MeasurableSingletonClass X] [MeasurableSingletonClass Y]

/-- A common decoder recovers risks under all losses and priors on this family. -/
theorem preserved [Countable X] [Countable Y]
    (model : Θ → PMF X) (W : X → PMF Y) (R : Y → PMF X)
    (h : ∀ t, ((model t).bind W).bind R = model t)
    (ℓ : Θ → A → ℝ≥0∞) (π : Measure Θ) :
    bayesRisk ℓ (kernel model) π = bayesRisk ℓ (kernel (fun t => (model t).bind W)) π ∧
      minimaxRisk ℓ (kernel model) = minimaxRisk ℓ (kernel (fun t => (model t).bind W)) := by
  rw [compose]
  exact riskRecovered (kernel model) (kernel W) (kernel R) ((recovery_iff model W R).mpr h) ℓ π

theorem preservedWithDivergence [Fintype X] [DecidableEq X] [Fintype Y] [DecidableEq Y]
    (model : Θ → PMF X) (W : X → PMF Y) (R : Y → PMF X)
    (h : ∀ t, ((model t).bind W).bind R = model t)
    (ℓ : Θ → A → ℝ≥0∞) (π : Measure Θ) (a b : Θ) :
    (bayesRisk ℓ (kernel model) π = bayesRisk ℓ (kernel (fun t => (model t).bind W)) π ∧
      minimaxRisk ℓ (kernel model) = minimaxRisk ℓ (kernel (fun t => (model t).bind W))) ∧
    Diagonal.umegaki (Diagonal.atoms ((model a).bind W).toMeasure)
        (Diagonal.atoms ((model b).bind W).toMeasure) =
      Diagonal.umegaki (Diagonal.atoms (model a).toMeasure) (Diagonal.atoms (model b).toMeasure) := by
  have result := riskAndDivergence (kernel model) (kernel W) (kernel R)
    ((recovery_iff model W R).mpr h) ℓ π a b
  rw [← compose] at result
  exact result

end Decisions
end NyeStack.Intake.Mass
```
