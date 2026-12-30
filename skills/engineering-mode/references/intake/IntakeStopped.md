# IntakeStopped

```lean
import IntakeRecovery
import Statlib.Testing.Sequential.KLDiv

open MeasureTheory Filtration InformationTheory ProbabilityTheory LeanInfoTheory.Shannon
open scoped ENNReal

noncomputable section

namespace NyeStack.Intake.Stopped

universe u v

section Experiment

variable {X Y : Type*} [MeasurableSpace X] [MeasurableSpace Y]

/-- The clock reports the index of the last observed coordinate, starting at zero. -/
abbrev Valid (τ : (ℕ → X) → ℕ) :=
  IsStoppingTime (piLE (X := fun _ : ℕ => X)) (fun ω => (τ ω : WithTop ℕ))

def observations (μ : Measure X) [IsProbabilityMeasure μ] (τ : (ℕ → X) → ℕ) : ℝ≥0∞ :=
  ∫⁻ ω, (τ ω + 1 : ℝ≥0∞) ∂(Measure.infinitePi fun _ : ℕ => μ)

/-- Both laws use the same stopping rule and the same prefix σ-algebra. -/
def divergence (μ ν : Measure X) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν]
    {τ : (ℕ → X) → ℕ} (hτ : Valid τ) : ℝ≥0∞ :=
  klDiv ((Measure.infinitePi fun _ : ℕ => μ).trim hτ.measurableSpace_le)
    ((Measure.infinitePi fun _ : ℕ => ν).trim hτ.measurableSpace_le)

theorem firstIncluded (μ : Measure X) [IsProbabilityMeasure μ] (τ : (ℕ → X) → ℕ) :
    1 ≤ observations μ τ := by
  have h := lintegral_mono (μ := Measure.infinitePi fun _ : ℕ => μ)
    (f := fun _ => (1 : ℝ≥0∞)) (g := fun ω => (τ ω + 1 : ℝ≥0∞)) (fun _ => le_add_self)
  simpa only [observations, lintegral_const, measure_univ, one_mul] using h

theorem information (μ ν : Measure X) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν]
    {τ : (ℕ → X) → ℕ} (hτ : Valid τ) :
    divergence μ ν hτ = observations μ τ * klDiv μ ν :=
  klDiv_trim_stoppingTime hτ

/-- A comparison across different clocks must account for the expected number of
observations under each first law. Infinite common counts cannot be cancelled. -/
theorem matched (μ ν : Measure X) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν]
    (ρ σ : Measure Y) [IsProbabilityMeasure ρ] [IsProbabilityMeasure σ]
    {τ : (ℕ → X) → ℕ} {υ : (ℕ → Y) → ℕ} (hτ : Valid τ) (hυ : Valid υ)
    (same : observations μ τ = observations ρ υ) (finite : observations μ τ ≠ ∞) :
    divergence μ ν hτ = divergence ρ σ hυ ↔ klDiv μ ν = klDiv ρ σ := by
  rw [information, information, ← same]
  exact ENNReal.mul_right_inj (ne_of_gt (lt_of_lt_of_le zero_lt_one (firstIncluded μ τ))) finite

def fixed (μ ν : Measure X) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν] (n : ℕ) : ℝ≥0∞ :=
  divergence μ ν (τ := fun _ => n) (isStoppingTime_const _ n)

theorem fixed_eq (μ ν : Measure X) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν] (n : ℕ) :
    fixed μ ν n = (n + 1 : ℝ≥0∞) * klDiv μ ν := by
  rw [fixed, information]
  simp [observations]

theorem zero_eq (μ ν : Measure X) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν] :
    fixed μ ν 0 = klDiv μ ν := by simp [fixed_eq]

/-- A stop at zero can already distinguish singular laws. -/
theorem zero_not_empty :
    fixed (Measure.dirac true) (Measure.dirac false) 0 = ∞ := by
  rw [zero_eq]
  have h := Diagonal.disjoint_infinite
  rwa [Diagonal.umegaki_eq_klDiv] at h

theorem fixed_iff (μ ν : Measure X) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν]
    (ρ σ : Measure Y) [IsProbabilityMeasure ρ] [IsProbabilityMeasure σ] (n : ℕ) :
    fixed μ ν n = fixed ρ σ n ↔ klDiv μ ν = klDiv ρ σ := by
  rw [fixed_eq, fixed_eq]
  exact ENNReal.mul_right_inj (by positivity) (by finiteness)

end Experiment

section Decisions

variable {X Y : Type*} [MeasurableSpace X] [MeasurableSpace Y] [Finite X] [Finite Y]
    [MeasurableSingletonClass X] [MeasurableSingletonClass Y]

/-- At each parameter, compare iid draws to iid draws from one covering mixture.
The reference law is mixed before repeated sampling. The stop can vary by comparison. -/
theorem familyAt {Θ : Type*} (model : Θ → PMF X) (W : X → PMF Y) (π : PMF Θ)
    (cover : ∀ t, (model t).support ⊆ (π.bind model).support) (n : Θ → ℕ) :
    IsSufficientChannel model W ↔ ∀ t,
      fixed ((model t).bind W).toMeasure ((π.bind model).bind W).toMeasure (n t) =
        fixed (model t).toMeasure (π.bind model).toMeasure (n t) := by
  simp only [fixed_iff]
  exact Mass.sufficient_iff_covered_kl model W π cover

/-- Sufficiency of a binary channel can be checked at any common deterministic stop. -/
theorem binaryAt (model : Bool → PMF X) (W : X → PMF Y)
    (support : (model false).support ⊆ (model true).support) (n : ℕ) :
    IsSufficientChannel model W ↔
      fixed ((model false).bind W).toMeasure ((model true).bind W).toMeasure n =
        fixed (model false).toMeasure (model true).toMeasure n := by
  rw [fixed_iff]
  exact isSufficientChannel_iff_klDiv_eq_bool model W support

/-- Different adaptive stopping rules are allowed on the two iid experiments.
The conclusion concerns sufficiency of the single-observation channel. -/
theorem binaryMatched (model : Bool → PMF X) (W : X → PMF Y)
    (support : (model false).support ⊆ (model true).support)
    {τ : (ℕ → X) → ℕ} {υ : (ℕ → Y) → ℕ} (hτ : Valid τ) (hυ : Valid υ)
    (same : observations ((model false).bind W).toMeasure υ = observations (model false).toMeasure τ)
    (finite : observations ((model false).bind W).toMeasure υ ≠ ∞) :
    IsSufficientChannel model W ↔
      divergence ((model false).bind W).toMeasure ((model true).bind W).toMeasure hυ =
        divergence (model false).toMeasure (model true).toMeasure hτ :=
  (isSufficientChannel_iff_klDiv_eq_bool model W support).trans
    (matched _ _ _ _ hυ hτ same finite).symm

end Decisions

/-- A stopped comparison can certify the single-observation decision problem.
The reference mixture and the prior used to evaluate decisions are independent inputs. -/
theorem decisionCertificate {Θ X Y : Type u} {A : Type v}
    [MeasurableSpace Θ] [Countable Θ] [MeasurableSingletonClass Θ]
    [MeasurableSpace X] [MeasurableSingletonClass X] [Finite X]
    [MeasurableSpace Y] [MeasurableSingletonClass Y] [Finite Y] [MeasurableSpace A]
    (model : Θ → PMF X) (W : X → PMF Y) (π : PMF Θ)
    (cover : ∀ t, (model t).support ⊆ (π.bind model).support) (n : Θ → ℕ)
    (h : ∀ t, fixed ((model t).bind W).toMeasure ((π.bind model).bind W).toMeasure (n t) =
      fixed (model t).toMeasure (π.bind model).toMeasure (n t))
    (ℓ : Θ → A → ℝ≥0∞) (ξ : Measure Θ) :
    bayesRisk ℓ (Mass.kernel model) ξ =
        bayesRisk ℓ (Mass.kernel (fun t => (model t).bind W)) ξ ∧
      minimaxRisk ℓ (Mass.kernel model) =
        minimaxRisk ℓ (Mass.kernel (fun t => (model t).bind W)) := by
  have hs := (familyAt model W π cover n).mpr h
  obtain ⟨R, hR⟩ := Mass.recover_rows model W hs
  exact Mass.preserved model W R hR ℓ ξ

end NyeStack.Intake.Stopped
```
