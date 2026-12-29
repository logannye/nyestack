# IntakeBridge

```lean
import IntakeFano
import IntakeQuantum

/-! Joint and product laws are two spectra in the same finite basis.
The risk bound uses natural log units and makes no assertion about an arbitrary quantum channel. -/

open MeasureTheory ProbabilityTheory InformationTheory
open scoped ENNReal

namespace NyeStack.Intake.Diagonal

section Decisions

variable {S T : Type*} [Fintype S] [Fintype T] [DecidableEq S] [DecidableEq T]
    [MeasurableSpace S] [MeasurableSpace T] [MeasurableSingletonClass S] [MeasurableSingletonClass T]

theorem againstProduct (ρ : Measure (S × T)) [IsProbabilityMeasure ρ] :
    umegaki (atoms ρ) (atoms (ρ.fst.prod ρ.snd)) = jointInformation ρ :=
  umegaki_eq_klDiv ρ (ρ.fst.prod ρ.snd)

theorem classicalInformation (ρ : Measure (S × T)) [IsProbabilityMeasure ρ]
    [FiniteSupport ρ] :
    umegaki (atoms ρ) (atoms (ρ.fst.prod ρ.snd)) = ENNReal.ofReal (measureMutualInfo ρ) :=
  (againstProduct ρ).trans (jointInformation_eq ρ)

theorem decisionLimit (ρ : Measure (Bool × T)) [IsProbabilityMeasure ρ] (predict : T → Bool) :
    ENNReal.ofReal (Real.binEntropy (ρ.real {w | w.1 = true}) -
      Real.binEntropy (ρ.real {w | w.1 ≠ predict w.2})) ≤
      umegaki (atoms ρ) (atoms (ρ.fst.prod ρ.snd)) := by
  rw [againstProduct]
  have pairFano (X : Bool × T → Bool) (Y : Bool × T → T) (hX : Measurable X) (hY : Measurable Y) :=
    binaryFano ρ hX hY predict
  have h := pairFano Prod.fst Prod.snd measurable_fst measurable_snd
  have e : (fun w : Bool × T => (w.1, w.2)) = id := rfl
  rw [e, Measure.map_id] at h
  exact h

end Decisions

section Alternate

variable {S T : Type*} [Fintype S] [Fintype T] [DecidableEq S] [DecidableEq T]
    [MeasurableSpace S] [MeasurableSpace T] [MeasurableSingletonClass S] [MeasurableSingletonClass T]
    (μ ν : Measure S) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν]
    (K : Kernel S T) [IsMarkovKernel K] (R : Kernel T S) [IsMarkovKernel R]
    (hμ : R ∘ₘ (K ∘ₘ μ) = μ) (hν : R ∘ₘ (K ∘ₘ ν) = ν)

include hμ hν in
theorem viaOrder :
    umegaki (atoms (K ∘ₘ μ)) (atoms (K ∘ₘ ν)) = umegaki (atoms μ) (atoms ν) :=
  recovery μ ν K R hμ hν

include hμ hν in
theorem viaMeasure :
    umegaki (atoms (K ∘ₘ μ)) (atoms (K ∘ₘ ν)) = umegaki (atoms μ) (atoms ν) := by
  rw [umegaki_eq_klDiv, umegaki_eq_klDiv]
  have backward := klDiv_comp_right_le (K ∘ₘ μ) (K ∘ₘ ν) R
  rw [hμ, hν] at backward
  exact le_antisymm (klDiv_comp_right_le μ ν K) backward

end Alternate
end NyeStack.Intake.Diagonal
```
