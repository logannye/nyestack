# IntakeInformationUse

```lean
import IntakeFano

open MeasureTheory ProbabilityTheory InformationTheory NyeStack.Intake
open scoped ENNReal

-- A finite-label risk bound stated against the original KL divergence.
theorem IntakeTarget.jointLaw (μ : Measure (Bool × Bool)) [IsProbabilityMeasure μ] :
    ENNReal.ofReal (Real.binEntropy (μ.real {w | w.1 = true}) -
      Real.binEntropy (μ.real {w | w.1 ≠ w.2})) ≤ klDiv μ (μ.fst.prod μ.snd) := by
  have h := binaryFano μ (X := (Prod.fst : Bool × Bool → Bool))
    (Y := (Prod.snd : Bool × Bool → Bool)) measurable_fst measurable_snd id
  have e : (fun z : Bool × Bool => (z.1,z.2)) = id := rfl
  rw [e, Measure.map_id] at h
  exact h

-- A full-domain decoder can undo flipping the first signal.
theorem IntakeTarget.flipSignal (μ : Measure (Bool × Bool)) [IsProbabilityMeasure μ] :
    jointInformation (μ.map fun w => (!w.1, w.2)) =
      jointInformation (μ.map fun w => (w.1, w.2)) := by
  apply decodedInformation μ (X := (Prod.fst : Bool × Bool → Bool))
    (Y := (Prod.snd : Bool × Bool → Bool)) measurable_fst measurable_snd (fun _ => True)
    (fun _ => trivial) Bool.not Bool.not
  intro m x _ hx
  change (!x) = m at hx
  change (!m) = x
  rw [← hx]
  cases x <;> rfl

-- One joint law can preserve information even when the original bit is unrecoverable.
theorem IntakeTarget.lawInsufficient : ¬ ∃ r, NyeStack.Observation.Works
    (NyeStack.Observation.exactTask (fun _ : Bool => True) (fun _ => false) id) r :=
  (preservedWithoutDecoder (Measure.dirac false)).2
```
