# IntakeQuantumUse

```lean
import IntakeQuantum
open MeasureTheory ProbabilityTheory InformationTheory NyeStack.Intake.Diagonal
open scoped ENNReal
theorem IntakeTarget.densityCheck (μ : Measure Bool) [IsProbabilityMeasure μ] : QuantumState.IsDensity (op (atoms μ)) := density μ
theorem IntakeTarget.infinityCheck : umegaki (atoms (Measure.dirac true)) (atoms (Measure.dirac false)) = ∞ := disjoint_infinite
```
