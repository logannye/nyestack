# IntakeFano

```lean
import IntakeEntropy
import Mathlib.Analysis.SpecialFunctions.BinaryEntropy
import Mathlib.Data.Set.Finite.Lemmas

/-!
# Statistical limits from side-information codes

A code needs to be injective only after fixing the observation. Its
unconditional entropy bounds the remaining uncertainty. For a binary
decision the error bit is such a code, even for a suboptimal rule.
-/

open MeasureTheory ProbabilityTheory
open scoped ENNReal

namespace NyeStack.Intake

variable {Ω S T U : Type*} [MeasurableSpace Ω] [MeasurableSpace S] [MeasurableSpace T]
  [MeasurableSpace U]

/-- For a finite-range source and side information, any residual code
invertible given the side information gives a lower bound on joint information. -/
theorem residualInformation [Countable S] [Countable T] [Countable U]
    [MeasurableSingletonClass S] [MeasurableSingletonClass T] [MeasurableSingletonClass U]
    (μ : Measure Ω) [IsProbabilityMeasure μ] {X : Ω → S} {Y : Ω → T}
    [FiniteRange X] [FiniteRange Y] (hX : Measurable X) (hY : Measurable Y)
    (code : T → S → U) (recover : ∀ t, Function.Injective (code t)) :
    ENNReal.ofReal (entropy X μ - entropy (fun w => code (Y w) (X w)) μ) ≤
      jointInformation (μ.map fun w => (X w, Y w)) := by
  haveI : Nonempty S := Nonempty.map X μ.nonempty_of_neZero
  haveI : Nonempty T := Nonempty.map Y μ.nonempty_of_neZero
  have hc : Measurable (fun w => code (Y w) (X w)) :=
    (measurable_of_countable (Function.uncurry code)).comp (hY.prodMk hX)
  haveI : FiniteRange (fun w => code (Y w) (X w)) := by
    change FiniteRange (Function.uncurry code ∘ fun w => (Y w, X w))
    infer_instance
  rw [(conditioning μ hX hY).2]
  refine ENNReal.ofReal_le_ofReal (sub_le_sub_left ?_ _)
  rw [← condEntropy_of_injective μ hX hY code recover]
  exact condEntropy_le_entropy μ hc hY

/-- Bool entropy in nats, including both endpoint laws. -/
theorem bitEntropy (μ : Measure Ω) [IsProbabilityMeasure μ]
    {X : Ω → Bool} (hX : Measurable X) :
    entropy X μ = Real.binEntropy (μ.real {w | X w = true}) := by
  have h : (μ.map X).real {false} = 1 - (μ.map X).real {true} := by
    rw [← probReal_compl_eq_one_sub (.singleton true)]
    have e : ({true} : Set Bool)ᶜ = {false} := by ext x; cases x <;> simp
    rw [e]
  change entropy X μ = Real.binEntropy (μ.real (X ⁻¹' {true}))
  rw [entropy_eq_sum, tsum_fintype, Fintype.sum_bool, h,
    map_measureReal_apply hX (.singleton true), Real.binEntropy_eq_negMulLog_add_negMulLog_one_sub]

/-- Binary Fano for an arbitrary deterministic decision from a finite-range observation. -/
theorem binaryFano [Countable T] [MeasurableSingletonClass T]
    (μ : Measure Ω) [IsProbabilityMeasure μ] {X : Ω → Bool} {Y : Ω → T}
    [FiniteRange Y] (hX : Measurable X) (hY : Measurable Y) (predict : T → Bool) :
    ENNReal.ofReal (Real.binEntropy (μ.real {w | X w = true}) -
      Real.binEntropy (μ.real {w | X w ≠ predict (Y w)})) ≤
      jointInformation (μ.map fun w => (X w, Y w)) := by
  let err : T → Bool → Bool := fun t x => decide (x ≠ predict t)
  have inject : ∀ t, Function.Injective (err t) := by
    intro t x y
    cases e : predict t <;> cases x <;> cases y <;> simp [err, e]
  have hm : Measurable (fun w => err (Y w) (X w)) :=
    (measurable_of_countable (Function.uncurry err)).comp (hY.prodMk hX)
  have h := residualInformation μ hX hY err inject
  rw [bitEntropy μ hX, bitEntropy μ hm] at h
  simpa only [err, decide_eq_true_eq] using h

/-- A finite classifier family attains its best error. Apply the bound to the
very same minimizing rule, including any ties. -/
theorem bestBinaryRule [Finite T] [MeasurableSingletonClass T]
    (μ : Measure Ω) [IsProbabilityMeasure μ] {X : Ω → Bool} {Y : Ω → T}
    (hX : Measurable X) (hY : Measurable Y) :
    ∃ rule : T → Bool,
      (∀ other : T → Bool, μ.real {w | X w ≠ rule (Y w)} ≤ μ.real {w | X w ≠ other (Y w)}) ∧
      ENNReal.ofReal (Real.binEntropy (μ.real {w | X w = true}) -
        Real.binEntropy (μ.real {w | X w ≠ rule (Y w)})) ≤
        jointInformation (μ.map fun w => (X w, Y w)) := by
  classical
  obtain ⟨rule, _, best⟩ := Set.exists_min_image (Set.univ : Set (T → Bool))
    (fun f => μ.real {w | X w ≠ f (Y w)}) (Set.toFinite _) ⟨fun _ => false, Set.mem_univ _⟩
  exact ⟨rule, fun f => best f (Set.mem_univ _), binaryFano μ hX hY rule⟩

/-- The numerical entropy bound alone cannot certify zero decision error.
The always-wrong rule has zero error entropy even at full error probability. -/
theorem wrongRule (μ : Measure Ω) [IsProbabilityMeasure μ] (X : Ω → Bool) :
    μ.real {w | X w ≠ !(X w)} = 1 ∧
    Real.binEntropy (μ.real {w | X w ≠ !(X w)}) = 0 := by
  have e : {w | X w ≠ !(X w)} = Set.univ := by
    ext w
    change (X w ≠ !(X w)) ↔ True
    cases X w <;> decide
  rw [e, probReal_univ, Real.binEntropy_one]
  exact ⟨rfl, rfl⟩

end NyeStack.Intake
```
