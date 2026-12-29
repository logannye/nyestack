# IntakeSpectral

```lean
import IntakeQuantum
import Quantum.TraceInequality.Basic
import Mathlib.Algebra.Algebra.Spectrum.Pi
import Mathlib.Analysis.SpecialFunctions.ContinuousFunctionalCalculus.ExpLog.Basic

/-! Identify the coordinate calculation with bounded-operator functional calculus.
The scalar function need only be continuous on the finite spectrum. -/

noncomputable section

namespace NyeStack.Intake.Diagonal

open MeasureTheory InformationTheory
open scoped ComplexOrder ENNReal

/-- The standard representation of the finite complex function algebra. -/
def diagonalRep (ι : Type*) [Fintype ι] [DecidableEq ι] :
    (ι → ℂ) →⋆ₐ[ℂ] HansenPedersen.L (EuclideanSpace ℂ ι) :=
  let diag : (ι → ℂ) →⋆ₐ[ℂ] Matrix ι ι ℂ :=
    { toAlgHom := Matrix.diagonalAlgHom ℂ
      map_star' := fun z => (Matrix.diagonal_conjTranspose z).symm }
  (Matrix.toEuclideanCLM (n := ι) (𝕜 := ℂ)).toStarAlgHom.comp diag

variable {ι : Type*} [Fintype ι] [DecidableEq ι]

/-- The finite spectral formula for any real function, with no distinctness or
invertibility condition on the diagonal entries. -/
theorem spectral_calculus (p : ι → ℝ) (g : ℝ → ℝ) :
    HansenPedersen.cfcR g (op p).toContinuousLinearMap =
      (op (fun i => g (p i))).toContinuousLinearMap := by
  let : ContinuousFunctionalCalculus ℝ (ι → ℂ) IsSelfAdjoint :=
    (IsSelfAdjoint.instIsometricContinuousFunctionalCalculus
      (A := ι → ℂ)).toContinuousFunctionalCalculus
  let φ := diagonalRep ι
  let z := fun i => algebraMap ℝ ℂ (p i)
  have he : ∀ i, IsSelfAdjoint (z i) :=
    fun i => cfc_predicate_algebraMap (A := ℂ) (p i)
  have hz : IsSelfAdjoint z := by
    change star z = z
    funext i
    exact (he i).star_eq
  have hg : ContinuousOn g (⋃ i, spectrum ℝ (z i)) := by
    apply Set.Finite.continuousOn
    apply Set.finite_iUnion
    intro i
    change Set.Finite (spectrum ℝ (algebraMap ℝ ℂ (p i)))
    rw [CFC.spectrum_algebraMap_eq]
    exact Set.finite_singleton _
  have hspec : ContinuousOn g (spectrum ℝ z) := by
    rw [Pi.spectrum_eq]
    exact hg
  have hφ : Continuous φ := φ.toAlgHom.toLinearMap.continuous_of_finiteDimensional
  have hmap := φ.map_cfc g z hspec hφ hz (IsSelfAdjoint.map φ hz)
  have hpoint : cfc g z = fun i => algebraMap ℝ ℂ (g (p i)) := by
    rw [cfc_map_pi (S := ℂ) (A := fun _ : ι => ℂ) (q := fun _ => IsSelfAdjoint) g z hg hz he]
    funext i
    exact cfc_algebraMap (A := ℂ) (p i) g
  rw [hpoint] at hmap
  exact hmap.symm

/-- Functional calculus agrees with the totalized real logarithm, including at zero. -/
theorem log_op (p : ι → ℝ) :
    (CFC.log (op p).toContinuousLinearMap).toLinearMap = op (fun i => Real.log (p i)) :=
  congrArg (fun A : HansenPedersen.L (EuclideanSpace ℂ ι) => A.toLinearMap)
    (spectral_calculus p Real.log)

section Operators

variable {H : Type*} [QuantumState.Qudit H] [Nontrivial H]

/-- The real trace before the support check. -/
def cfcTrace (A B : HansenPedersen.L H) : ℝ :=
  (QuantumState.Tr
    (A.toLinearMap * ((CFC.log A).toLinearMap - (CFC.log B).toLinearMap))).re

open scoped Classical in
/-- Extended trace formula for normalized density operators. -/
def cfcDivergence (A B : HansenPedersen.L H) : ℝ≥0∞ :=
  if LinearMap.ker B.toLinearMap ≤ LinearMap.ker A.toLinearMap
  then ENNReal.ofReal (cfcTrace A B) else ∞

end Operators

variable [Nonempty ι]

theorem cfcTrace_op (p q : ι → ℝ) :
    cfcTrace (op p).toContinuousLinearMap (op q).toContinuousLinearMap = traceLog p q := by
  rewrite [cfcTrace, log_op, log_op, traceLog]
  rfl

theorem cfcDivergence_op (p q : ι → ℝ) :
    cfcDivergence (op p).toContinuousLinearMap (op q).toContinuousLinearMap = umegaki p q := by
  rewrite [cfcDivergence, cfcTrace_op, umegaki]
  rfl

/-- For diagonal density operators the support-sensitive bounded-operator expression
is classical KL, including the infinite branch. -/
theorem cfcDivergence_eq_klDiv [MeasurableSpace ι] [MeasurableSingletonClass ι]
    (μ ν : Measure ι) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν] :
    cfcDivergence (op (atoms μ)).toContinuousLinearMap
      (op (atoms ν)).toContinuousLinearMap = klDiv μ ν :=
  (cfcDivergence_op _ _).trans (umegaki_eq_klDiv μ ν)

/-- For orthogonal pure states, the trace alone gives zero while the divergence is infinite. -/
theorem trace_without_support_fails :
    let A := (op (atoms (Measure.dirac true))).toContinuousLinearMap
    let B := (op (atoms (Measure.dirac false))).toContinuousLinearMap
    cfcTrace A B = 0 ∧ cfcDivergence A B = ∞ := by
  have hlog (i j : Bool) : Real.log (atoms (Measure.dirac i) j) = 0 := by
    rw [atoms, Measure.dirac_real_apply]
    by_cases h : i ∈ ({j} : Set Bool)
    · rw [Set.indicator_of_mem h]
      exact Real.log_one
    · rw [Set.indicator_of_notMem h, Real.log_zero]
  dsimp only
  constructor
  · rw [cfcTrace_op, traceLog_eq_sum]
    exact Finset.sum_eq_zero (fun i _ => by rw [hlog true i, hlog false i, sub_self, mul_zero])
  · rw [cfcDivergence_op, disjoint_infinite]

end NyeStack.Intake.Diagonal
```
