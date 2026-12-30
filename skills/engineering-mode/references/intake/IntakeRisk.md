# IntakeRisk

```lean
import IntakeObservation
import IntakeBridge
import Mathlib.CategoryTheory.Comma.Over.Basic
import Mathlib.Probability.Decision.Risk.Basic
import Mathlib.Probability.Distributions.Bernoulli
import Mathlib.Probability.Kernel.Category.Stoch

open CategoryTheory MeasureTheory ProbabilityTheory
open scoped ENNReal

noncomputable section

namespace NyeStack.Intake

universe u v

namespace Experiment

variable {Θ : Stoch.{u}} {A : Type v} [MeasurableSpace A]

/-- A morphism between experiments over the same parameter is a postprocessing
whose action realizes the entire destination experiment, at every parameter. -/
theorem process {P Q : Under Θ} (f : P ⟶ Q) :
    f.right.hom.hom ∘ₖ P.hom.hom.hom = Q.hom.hom.hom :=
  congrArg (fun k : Θ ⟶ Q.right => k.hom.hom) (Under.w f)

/-- Fix the loss and prior before comparing observations. -/
def bayes (ℓ : Θ.obj → A → ℝ≥0∞) (π : Measure Θ.obj) : Under Θ ⥤ ℝ≥0∞ :=
  orderedValue (fun P : Under Θ => bayesRisk ℓ P.hom.hom.hom π) fun {P _} f => by
    rw [← process f]
    exact bayesRisk_le_bayesRisk_comp ℓ P.hom.hom.hom π f.right.hom.hom

def minimax (ℓ : Θ.obj → A → ℝ≥0∞) : Under Θ ⥤ ℝ≥0∞ :=
  orderedValue (fun P : Under Θ => minimaxRisk ℓ P.hom.hom.hom) fun {P _} f => by
    rw [← process f]
    exact minimaxRisk_le_minimaxRisk_comp ℓ P.hom.hom.hom f.right.hom.hom

/-- Mutual postprocessing preserves both optimal values. No optimal rule need exist. -/
theorem equivalentRisks {P Q : Under Θ} (f : P ⟶ Q) (g : Q ⟶ P)
    (ℓ : Θ.obj → A → ℝ≥0∞) (π : Measure Θ.obj) :
    bayesRisk ℓ P.hom.hom.hom π = bayesRisk ℓ Q.hom.hom.hom π ∧
      minimaxRisk ℓ P.hom.hom.hom = minimaxRisk ℓ Q.hom.hom.hom :=
  ⟨mutualValue (bayes (Θ := Θ) ℓ π) f g, mutualValue (minimax (Θ := Θ) ℓ) f g⟩

abbrev space (X : Type u) [MeasurableSpace X] : Stoch.{u} := ⟨SFinKer.of X⟩

def channel {X Y : Type u} [MeasurableSpace X] [MeasurableSpace Y]
    (K : Kernel X Y) [IsMarkovKernel K] : space X ⟶ space Y :=
  ⟨⟨K, inferInstance⟩, inferInstance⟩

end Experiment

section Recovery

variable {Θ X Y : Type u} {A : Type v} [MeasurableSpace Θ] [MeasurableSpace X]
    [MeasurableSpace Y] [MeasurableSpace A]

/-- Recovery is required on the family of laws, with one decoder for all parameters. -/
theorem riskRecovered (P : Kernel Θ X) [IsMarkovKernel P]
    (K : Kernel X Y) [IsMarkovKernel K] (R : Kernel Y X) [IsMarkovKernel R]
    (h : R ∘ₖ (K ∘ₖ P) = P) (ℓ : Θ → A → ℝ≥0∞) (π : Measure Θ) :
    bayesRisk ℓ P π = bayesRisk ℓ (K ∘ₖ P) π ∧
      minimaxRisk ℓ P = minimaxRisk ℓ (K ∘ₖ P) := by
  let p := Under.mk (Experiment.channel P)
  let q := Under.mk (Experiment.channel (K ∘ₖ P))
  have f : p ⟶ q := Under.homMk (Experiment.channel K) rfl
  have g : q ⟶ p := Under.homMk (Experiment.channel R)
    (by apply WideSubcategory.hom_ext StochHom; apply SFinKer.hom_ext; exact h)
  exact Experiment.equivalentRisks f g ℓ π

/-- The same recovery hypothesis certifies decision risks and every pair of finite
diagonal spectra. The observation spaces here are finite, the parameter space need not be. -/
theorem riskAndDivergence [Fintype X] [DecidableEq X] [MeasurableSingletonClass X]
    [Fintype Y] [DecidableEq Y] [MeasurableSingletonClass Y]
    (P : Kernel Θ X) [IsMarkovKernel P] (K : Kernel X Y) [IsMarkovKernel K]
    (R : Kernel Y X) [IsMarkovKernel R] (h : R ∘ₖ (K ∘ₖ P) = P)
    (ℓ : Θ → A → ℝ≥0∞) (π : Measure Θ) (a b : Θ) :
    (bayesRisk ℓ P π = bayesRisk ℓ (K ∘ₖ P) π ∧
      minimaxRisk ℓ P = minimaxRisk ℓ (K ∘ₖ P)) ∧
    Diagonal.umegaki (Diagonal.atoms ((K ∘ₖ P) a)) (Diagonal.atoms ((K ∘ₖ P) b)) =
      Diagonal.umegaki (Diagonal.atoms (P a)) (Diagonal.atoms (P b)) := by
  have recover (i : Θ) : R ∘ₘ (K ∘ₘ P i) = P i :=
    congrArg (fun q : Kernel Θ X => q i) h
  exact ⟨riskRecovered P K R h ℓ π,
    Diagonal.viaMeasure (P a) (P b) K R (recover a) (recover b)⟩

end Recovery

namespace Experiment

/-- Even a randomized decoder cannot be a global left inverse after a collision. -/
theorem noLeftInverse {X Y : Type*} [MeasurableSpace X] [MeasurableSpace Y]
    [MeasurableSingletonClass X] (K : Kernel X Y) (x y : X)
    (hne : x ≠ y) (same : K x = K y) (R : Kernel Y X) : R ∘ₖ K ≠ Kernel.id := by
  intro h
  have e : (R ∘ₖ K) x = (R ∘ₖ K) y := by rw [Kernel.comp_apply, Kernel.comp_apply, same]
  rw [h, Kernel.id_apply, Kernel.id_apply] at e
  exact hne (dirac_eq_dirac_iff.mp e)

def fair : Measure Bool := bernoulliMeasure true false unitInterval.half

instance : IsProbabilityMeasure fair := by unfold fair; infer_instance

def dropBit : Kernel (Bool × Bool) Bool := Kernel.deterministic Prod.fst measurable_fst

instance : IsMarkovKernel dropBit := by unfold dropBit; infer_instance

def addBit : Kernel Bool (Bool × Bool) := Kernel.id ×ₖ Kernel.const Bool fair

instance : IsMarkovKernel addBit := by unfold addBit; infer_instance

theorem dropAdded : dropBit ∘ₖ addBit = Kernel.id := by
  unfold dropBit addBit
  rw [Kernel.deterministic_comp_eq_map, ← Kernel.fst_eq, Kernel.fst_prod]

/-- Discarding and redrawing independent noise recovers the experiment, even
though the original noise realization cannot be reconstructed from the label. -/
theorem noisyLabel {A : Type*} [MeasurableSpace A] (ℓ : Bool → A → ℝ≥0∞)
    (π : Measure Bool) :
    (bayesRisk ℓ addBit π = bayesRisk ℓ Kernel.id π ∧
      minimaxRisk ℓ addBit = minimaxRisk ℓ (Kernel.id : Kernel Bool Bool)) ∧
      ∀ R : Kernel Bool (Bool × Bool), R ∘ₖ dropBit ≠ Kernel.id := by
  have recover : addBit ∘ₖ (dropBit ∘ₖ addBit) = addBit := by
    rw [dropAdded, Kernel.comp_id]
  have risks := riskRecovered addBit dropBit addBit recover ℓ π
  rw [dropAdded] at risks
  exact ⟨risks, noLeftInverse dropBit (false, false) (false, true) (by decide)
    (by rw [dropBit, Kernel.deterministic_apply, Kernel.deterministic_apply])⟩

/-- The prior mixture is reproduced by a constant channel. No decoder can restore both
rows of the identity experiment from that channel. -/
theorem mixtureOnly :
    Kernel.const Bool fair ∘ₘ fair = fair ∧
      ∀ R : Kernel Bool Bool, R ∘ₖ Kernel.const Bool fair ≠ Kernel.id := by
  refine ⟨?_, noLeftInverse (Kernel.const Bool fair) false true Bool.false_ne_true rfl⟩
  rw [Measure.const_comp, measure_univ, one_smul]

theorem fairMass (b : Bool) : fair {b} = ENNReal.ofReal (1 / 2) := by
  unfold fair
  cases b
  · rw [bernoulliMeasure_apply_singleton_right unitInterval.half (Ne.symm Bool.false_ne_true),
      unitInterval.symm_half, ← ENNReal.ofReal_coe_nnreal]
    rfl
  · rw [bernoulliMeasure_apply_singleton_left unitInterval.half (Ne.symm Bool.false_ne_true),
      ← ENNReal.ofReal_coe_nnreal]
    rfl

def bitError (θ y : Bool) : ℝ≥0∞ := ({!y} : Set Bool).indicator 1 θ

/-- Keeping the fair prior mixture alone permits a strict increase in optimal risk. -/
theorem guessingCost :
    bayesRisk bitError Kernel.id fair = 0 ∧
      bayesRisk bitError (Kernel.const Bool fair) fair = ENNReal.ofReal (1 / 2) ∧
      bayesRisk bitError Kernel.id fair < bayesRisk bitError (Kernel.const Bool fair) fair := by
  have exactLabel : bayesRisk bitError Kernel.id fair = 0 := by
    apply le_antisymm _ bot_le
    refine (bayesRisk_le_avgRisk bitError Kernel.id Kernel.id fair).trans ?_
    have diagonal (b : Bool) : bitError b b = 0 := by
      cases b <;> simp [bitError]
    simp [avgRisk, Kernel.id_apply, diagonal]
  have blind : bayesRisk bitError (Kernel.const Bool fair) fair = ENNReal.ofReal (1 / 2) := by
    have cost (b : Bool) : ∫⁻ θ, bitError θ b ∂fair = ENNReal.ofReal (1 / 2) :=
      (lintegral_indicator_one (measurableSet_singleton (!b))).trans (fairMass (!b))
    rw [bayesRisk_const (ℓ := bitError) (measurable_of_finite _) fair fair]
    simp only [cost, iInf_const]
  refine ⟨exactLabel, blind, ?_⟩
  rw [exactLabel, blind]
  exact ENNReal.ofReal_pos.mpr (half_pos one_pos)

/-- False is sent to false, while true is randomized. -/
def blend : Kernel Bool Bool := Kernel.boolKernel (Measure.dirac false) fair

instance : IsMarkovKernel blend := by unfold blend; infer_instance

/-- Directed KL is infinite both before and after the channel. The output laws
satisfy the reverse absolute continuity relation, while the input laws do not. -/
theorem infiniteAgreement :
    InformationTheory.klDiv (blend true) (blend false) = ∞ ∧
      InformationTheory.klDiv (blend true) (blend false) =
        InformationTheory.klDiv (Measure.dirac true) (Measure.dirac false) ∧
      ∀ R : Kernel Bool Bool, R ∘ₖ blend ≠ Kernel.id := by
  have positive (b : Bool) : fair {b} ≠ 0 :=
    ne_of_gt ((fairMass b).symm ▸ ENNReal.ofReal_pos.mpr (half_pos one_pos))
  have output : InformationTheory.klDiv (blend true) (blend false) = ∞ := by
    apply InformationTheory.klDiv_of_not_ac
    intro h
    exact positive true (h (show Measure.dirac false {true} = 0 by simp))
  have input := Diagonal.disjoint_infinite
  rw [Diagonal.umegaki_eq_klDiv] at input
  refine ⟨output, output.trans input.symm, ?_⟩
  have dominated : blend false ≪ blend true := by
    change Measure.dirac false ≪ fair
    apply Measure.AbsolutelyContinuous.mk
    intro s hs h
    apply (dirac_eq_zero_iff_notMem hs).mpr
    intro hf
    exact positive false (measure_mono_null (Set.singleton_subset_iff.mpr hf) h)
  intro R inv
  have back := dominated.comp_right R
  change (R ∘ₖ blend) false ≪ (R ∘ₖ blend) true at back
  rw [inv, Kernel.id_apply, Kernel.id_apply] at back
  have zero := back (show Measure.dirac true {false} = 0 by simp)
  exact one_ne_zero ((Measure.dirac_apply_of_mem (Set.mem_singleton false)).symm.trans zero)

end Experiment
end NyeStack.Intake
```
