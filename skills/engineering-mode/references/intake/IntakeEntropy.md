# IntakeEntropy

```lean
/-
The definition jointInformation and the three composition lemmas and data
processing theorem below adapt Statlib for Lean 4.37.1 in a separate namespace.
Statlib at 2f95b5d2b171874fe9bf89cf9c003a7c09289fee
  Statlib/ForMathlib/Probability/Kernel/Composition/Lemmas.lean
  Statlib/Divergence/MutualInformation/Basic.lean
Copyright (c) 2026 Rémy Degenne. All rights reserved.
Released under Apache 2.0 license as described in Apache-2.0.txt.
Authors of the adapted material: Rémy Degenne
-/
import Observation
import Mathlib.InformationTheory.KullbackLeibler.DataProcessing
import Mathlib.MeasureTheory.Integral.Bochner.SumMeasure
import Mathlib.MeasureTheory.MeasurableSpace.Instances
import Mathlib.Probability.Kernel.Composition.Lemmas
import Mathlib.Tactic.Ring
import PFR.ForMathlib.Entropy.Basic

/-!
# Mutual information through two representations

The law of a pair identifies PFR's finite-range information in nats with
KL divergence from the product of its marginals. The kernel inequalities
also apply beyond finite alphabets and retain infinite divergence.
-/

open MeasureTheory ProbabilityTheory InformationTheory
open scoped ENNReal

namespace NyeStack.Intake

variable {α β γ δ Ω : Type*} [MeasurableSpace α] [MeasurableSpace β]
  [MeasurableSpace γ] [MeasurableSpace δ] [MeasurableSpace Ω]

/-- Statlib's joint-law quantity, separated from PFR's real-valued mutualInfo. -/
noncomputable def jointInformation (ρ : Measure (α × β)) : ℝ≥0∞ :=
  klDiv ρ (ρ.fst.prod ρ.snd)

private theorem firstProcessed (ρ : Measure (α × β))
    (κ : Kernel α γ) [IsSFiniteKernel κ] (η : Kernel β δ) [IsMarkovKernel η] :
    ((κ ∥ₖ η) ∘ₘ ρ).fst = κ ∘ₘ ρ.fst := by
  ext s hs
  rw [Measure.fst_apply hs, Measure.bind_apply (measurable_fst hs) (Kernel.aemeasurable _),
    Measure.bind_apply hs (Kernel.aemeasurable _), Measure.fst,
    lintegral_map (κ.measurable_coe hs) measurable_fst]
  congr with p
  rw [show Prod.fst ⁻¹' s = s ×ˢ (Set.univ : Set δ) by ext; simp,
    Kernel.parallelComp_apply_prod]
  simp

private theorem secondProcessed (ρ : Measure (α × β))
    (κ : Kernel α γ) [IsMarkovKernel κ] (η : Kernel β δ) [IsSFiniteKernel η] :
    ((κ ∥ₖ η) ∘ₘ ρ).snd = η ∘ₘ ρ.snd := by
  ext s hs
  rw [Measure.snd_apply hs, Measure.bind_apply (measurable_snd hs) (Kernel.aemeasurable _),
    Measure.bind_apply hs (Kernel.aemeasurable _), Measure.snd,
    lintegral_map (η.measurable_coe hs) measurable_snd]
  congr with p
  rw [show Prod.snd ⁻¹' s = (Set.univ : Set γ) ×ˢ s by ext; simp,
    Kernel.parallelComp_apply_prod]
  simp

private theorem processProduct (μ : Measure α) [SFinite μ] (ν : Measure β) [SFinite ν]
    (κ : Kernel α γ) [IsSFiniteKernel κ] (η : Kernel β δ) [IsSFiniteKernel η] :
    (κ ∘ₘ μ).prod (η ∘ₘ ν) = (κ ∥ₖ η) ∘ₘ (μ.prod ν) := by
  rw [Measure.prod_comp_right, Measure.prod_comp_left, Measure.comp_assoc,
    Kernel.parallelComp_comp_parallelComp, Kernel.id_comp, Kernel.comp_id]

/-- Independent local randomizations can only decrease information. -/
theorem processInformation (ρ : Measure (α × β)) [IsFiniteMeasure ρ]
    (κ : Kernel α γ) [IsMarkovKernel κ] (η : Kernel β δ) [IsMarkovKernel η] :
    jointInformation ((κ ∥ₖ η) ∘ₘ ρ) ≤ jointInformation ρ := by
  rw [jointInformation, jointInformation, firstProcessed, secondProcessed, processProduct]
  exact klDiv_comp_right_le _ _ _

/-- It suffices to recover this joint distribution. No inverse on all inputs is needed. -/
theorem recoveredInformation (ρ : Measure (α × β)) [IsFiniteMeasure ρ]
    (κ : Kernel α γ) [IsMarkovKernel κ] (η : Kernel β δ) [IsMarkovKernel η]
    (f : Kernel γ α) [IsMarkovKernel f] (g : Kernel δ β) [IsMarkovKernel g]
    (recover : (f ∥ₖ g) ∘ₘ ((κ ∥ₖ η) ∘ₘ ρ) = ρ) :
    jointInformation ((κ ∥ₖ η) ∘ₘ ρ) = jointInformation ρ :=
  le_antisymm (processInformation ρ κ η) <| calc
    jointInformation ρ = jointInformation ((f ∥ₖ g) ∘ₘ ((κ ∥ₖ η) ∘ₘ ρ)) :=
      congrArg jointInformation recover.symm
    _ ≤ _ := processInformation _ f g

section FiniteSupport

variable [MeasurableSingletonClass α] [MeasurableSingletonClass β]

private theorem marginalAtoms (ρ : Measure (α × β)) (x : α) (y : β) (h : ρ {(x, y)} ≠ 0) :
    ρ.fst {x} ≠ 0 ∧ ρ.snd {y} ≠ 0 := by
  rw [Measure.fst_apply (.singleton _), Measure.snd_apply (.singleton _)]
  exact ⟨fun e => h (measure_mono_null (Set.singleton_subset_iff.mpr rfl) e),
         fun e => h (measure_mono_null (Set.singleton_subset_iff.mpr rfl) e)⟩

/-- The product of the marginals dominates every finitely supported joint law. -/
theorem jointDominated (ρ : Measure (α × β)) [IsFiniteMeasure ρ] [FiniteSupport ρ] :
    ρ ≪ ρ.fst.prod ρ.snd := by
  intro s hs
  refine measure_mono_null ?_ (measure_compl_support ρ)
  rintro ⟨x,y⟩ hxy hmem
  obtain ⟨hx, hy⟩ := marginalAtoms ρ x y (mem_support.mp hmem)
  have he : ρ.fst.prod ρ.snd {(x,y)} = 0 :=
    measure_mono_null (Set.singleton_subset_iff.mpr hxy) hs
  rw [← Set.singleton_prod_singleton, Measure.prod_prod] at he
  exact mul_ne_zero hx hy he

private theorem entropyIntegral (μ : Measure α) [IsProbabilityMeasure μ] [FiniteSupport μ] :
    measureEntropy μ = -(∫ x, Real.log (μ.real {x}) ∂μ) := by
  have h : ∫ x in (μ.support : Set α), Real.log (μ.real {x}) ∂μ =
      ∫ x, Real.log (μ.real {x}) ∂μ := by
    rw [Measure.restrict_eq_self_of_ae_mem (s := (μ.support : Set α)) (ae_mem_support μ)]
  rw [measureEntropy_of_isProbabilityMeasure_finite (measure_compl_support μ),
    ← h, setIntegral_finset _ IntegrableOn.finset]
  simp only [smul_eq_mul, Real.negMulLog, neg_mul, Finset.sum_neg_distrib]

private theorem atomLogRatio (ρ : Measure (α × β)) [IsProbabilityMeasure ρ]
    [FiniteSupport ρ] (x : α) (y : β) (h : ρ {(x,y)} ≠ 0) :
    llr ρ (ρ.fst.prod ρ.snd) (x,y) =
      Real.log (ρ.real {(x,y)}) - (Real.log (ρ.fst.real {x}) + Real.log (ρ.snd.real {y})) := by
  obtain ⟨hx,hy⟩ := marginalAtoms ρ x y h
  have h₁ : ρ.fst.real {x} ≠ 0 := (measureReal_ne_zero_iff (measure_ne_top _ _)).mpr hx
  have h₂ : ρ.snd.real {y} ≠ 0 := (measureReal_ne_zero_iff (measure_ne_top _ _)).mpr hy
  have h₃ : ρ.real {(x,y)} ≠ 0 := (measureReal_ne_zero_iff (measure_ne_top _ _)).mpr h
  have e := Measure.setIntegral_toReal_rnDeriv (jointDominated ρ) {(x,y)}
  rw [integral_singleton, smul_eq_mul] at e
  have prod : (ρ.fst.prod ρ.snd).real {(x,y)} = ρ.fst.real {x} * ρ.snd.real {y} := by
    rw [← Set.singleton_prod_singleton, measureReal_prod_prod]
  rw [prod] at e
  have h₄ : (ρ.rnDeriv (ρ.fst.prod ρ.snd) (x,y)).toReal ≠ 0 := by
    intro hz
    rw [hz, mul_zero] at e
    exact h₃ e.symm
  rw [llr, ← e, Real.log_mul (mul_ne_zero h₁ h₂) h₄, Real.log_mul h₁ h₂]
  ring

/-- No full-support assumption. The equality holds on the support of a discrete probability law. -/
theorem jointInformation_toReal (ρ : Measure (α × β)) [IsProbabilityMeasure ρ]
    [FiniteSupport ρ] : (jointInformation ρ).toReal = measureMutualInfo ρ := by
  haveI hf : FiniteSupport ρ.fst := finiteSupport_of_comp measurable_fst
  haveI hs : FiniteSupport ρ.snd := finiteSupport_of_comp measurable_snd
  have left : ∫ x, Real.log (ρ.fst.real {x}) ∂ρ.fst =
      ∫ z, Real.log (ρ.fst.real {z.1}) ∂ρ :=
    integral_map measurable_fst.aemeasurable
      (integrable_of_finiteSupport ρ.fst).aestronglyMeasurable
  have right : ∫ y, Real.log (ρ.snd.real {y}) ∂ρ.snd =
      ∫ z, Real.log (ρ.snd.real {z.2}) ∂ρ :=
    integral_map measurable_snd.aemeasurable
      (integrable_of_finiteSupport ρ.snd).aestronglyMeasurable
  change (klDiv ρ (ρ.fst.prod ρ.snd)).toReal =
    measureEntropy ρ.fst + measureEntropy ρ.snd - measureEntropy ρ
  rw [toReal_klDiv_of_measure_eq (jointDominated ρ) (by simp),
    entropyIntegral ρ.fst, entropyIntegral ρ.snd, entropyIntegral ρ, left, right]
  calc
    _ = ∫ z, Real.log (ρ.real {z}) -
        (Real.log (ρ.fst.real {z.1}) + Real.log (ρ.snd.real {z.2})) ∂ρ :=
          integral_congr_finiteSupport (fun z hz => atomLogRatio ρ z.1 z.2 hz)
    _ = _ := by
      rw [integral_sub (integrable_of_finiteSupport ρ) (integrable_of_finiteSupport ρ),
        integral_add (integrable_of_finiteSupport ρ) (integrable_of_finiteSupport ρ)]
      ring

/-- Finite support also rules out the infinite value erased by toReal. -/
theorem jointInformation_eq (ρ : Measure (α × β)) [IsProbabilityMeasure ρ]
    [FiniteSupport ρ] : jointInformation ρ = ENNReal.ofReal (measureMutualInfo ρ) := by
  rw [← jointInformation_toReal ρ, ENNReal.ofReal_toReal]
  exact klDiv_ne_top (jointDominated ρ) (integrable_of_finiteSupport ρ)

/-- The translation is valid on the joint law, for arbitrary measurable source spaces. -/
theorem pairInformation (μ : Measure Ω) [IsProbabilityMeasure μ]
    {X : Ω → α} {Y : Ω → β} [FiniteRange X] [FiniteRange Y]
    (hX : Measurable X) (hY : Measurable Y) :
    jointInformation (μ.map fun w => (X w, Y w)) = ENNReal.ofReal (mutualInfo X Y μ) := by
  rw [jointInformation_eq]
  change ENNReal.ofReal
    (measureEntropy (μ.map fun w => (X w, Y w)).fst +
      measureEntropy (μ.map fun w => (X w, Y w)).snd -
      measureEntropy (μ.map fun w => (X w, Y w))) = _
  rw [Measure.fst_map_prodMk hX hY, Measure.snd_map_prodMk hX hY, mutualInfo_def,
    entropy_def, entropy_def, entropy_def]

end FiniteSupport

section Channels

variable [MeasurableSingletonClass α] [MeasurableSingletonClass β]
  {X : Ω → α} {Y : Ω → β} [FiniteRange X] [FiniteRange Y]

/-- The output need not have finite range. Input information alone bounds the output. -/
theorem finiteInputBound (μ : Measure Ω) [IsProbabilityMeasure μ]
    (hX : Measurable X) (hY : Measurable Y)
    (κ : Kernel α γ) [IsMarkovKernel κ] (η : Kernel β δ) [IsMarkovKernel η] :
    jointInformation ((κ ∥ₖ η) ∘ₘ (μ.map fun w => (X w, Y w))) ≤
      ENNReal.ofReal (mutualInfo X Y μ) :=
  (processInformation _ κ η).trans_eq (pairInformation μ hX hY)

/-- Average conditional entropy and the exact information deficit, in nats. -/
theorem conditioning [Countable α] [Countable β] (μ : Measure Ω) [IsProbabilityMeasure μ]
    (hX : Measurable X) (hY : Measurable Y) :
    condEntropy X Y μ ≤ entropy X μ ∧
      jointInformation (μ.map fun w => (X w, Y w)) =
        ENNReal.ofReal (entropy X μ - condEntropy X Y μ) := by
  refine ⟨condEntropy_le_entropy μ hX hY, ?_⟩
  rw [entropy_sub_condEntropy μ hX hY, pairInformation μ hX hY]

/-- A non-independent source loses information strictly when the second reading is erased. -/
theorem erasureLoss (μ : Measure Ω) [IsProbabilityMeasure μ]
    (hX : Measurable X) (hY : Measurable Y) (dependent : ¬IndepFun X Y μ) (c : β) :
    mutualInfo X (fun _ => c) μ < mutualInfo X Y μ := by
  rw [mutualInfo_const hX c]
  exact lt_of_le_of_ne (mutualInfo_nonneg hX hY μ)
    (Ne.symm fun e => dependent ((mutualInfo_eq_zero hX hY).mp e))

end Channels

section Decoder

open NyeStack.Observation

/-- Recovering a reading on each attainable fiber preserves information.
The domain here is the one supported by the existing observation interface. -/
theorem decodedInformation {S M : Type} [MeasurableSpace S] [MeasurableSpace M]
    [Countable S] [Countable M] [MeasurableSingletonClass S] [MeasurableSingletonClass M]
    [Countable β] [MeasurableSingletonClass β]
    (μ : Measure Ω) [IsProbabilityMeasure μ] {X : Ω → S} {Y : Ω → β}
    [FiniteRange X] [FiniteRange Y] (hX : Measurable X) (hY : Measurable Y)
    (allow : S → Prop) (valid : ∀ w, allow (X w))
    (read : S → M) (decode : M → S)
    (ok : ∀ m, Common (exactTask allow read id) m (decode m)) :
    jointInformation (μ.map fun w => (read (X w), Y w)) =
      jointInformation (μ.map fun w => (X w, Y w)) := by
  have recover := (entire (exactTask allow read id) decode).mpr ok
  have onSource : decode ∘ (read ∘ X) = X := funext fun w => recover (X w) (valid w)
  have hm : Measurable (read ∘ X) := (measurable_of_countable read).comp hX
  have upper := mutual_comp_le μ hX hY read
  have lower := mutual_comp_le μ hm hY decode
  rw [onSource] at lower
  exact (pairInformation μ hm hY).trans
    ((congrArg ENNReal.ofReal (le_antisymm upper lower)).trans (pairInformation μ hX hY).symm)

/-- Equality for one partner law does not supply a pointwise decoder for the original reading. -/
theorem preservedWithoutDecoder (μ : Measure Bool) [IsProbabilityMeasure μ] :
    jointInformation (μ.map fun w => (w, false)) =
        jointInformation (μ.map fun _ => (false, false)) ∧
      ¬ ∃ r, Works (exactTask (fun _ : Bool => True) (fun _ => false) id) r := by
  constructor
  · have hi : Measurable (id : Bool → Bool) := measurable_id
    have hc : Measurable (fun _ : Bool => false) := measurable_const
    exact (pairInformation μ hi hc).trans
      ((congrArg ENNReal.ofReal ((mutualInfo_const (μ := μ) hi false).trans
        (mutualInfo_const (μ := μ) hc false).symm)).trans (pairInformation μ hc hc).symm)
  · exact separate (valid := fun _ : Bool => True) (measure := fun _ => false)
      (want := id) false true trivial trivial rfl Bool.false_ne_true

end Decoder

end NyeStack.Intake
```
