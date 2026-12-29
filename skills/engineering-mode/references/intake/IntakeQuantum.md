# IntakeQuantum

```lean
import Quantum.QuantumMechanics.QuantumState
import Mathlib.Analysis.InnerProductSpace.Positive
import Mathlib.Basic.Complex.BigOperators
import Mathlib.InformationTheory.KullbackLeibler.DataProcessing
import Mathlib.LinearAlgebra.Matrix.PosDef
import Mathlib.LinearAlgebra.Trace
import Mathlib.MeasureTheory.Integral.Bochner.SumMeasure
import Mathlib.MeasureTheory.MeasurableSpace.Instances

/-! Diagonal states in one specified orthonormal basis. The spectral logarithm is evaluated
on the entries in that basis. Channels here act on the diagonal probability laws. -/

noncomputable section

namespace NyeStack.Intake

open MeasureTheory InformationTheory ProbabilityTheory
open scoped ENNReal ComplexOrder

/-- Pairwise data processing in both directions and exact recovery suffice, even at infinity. -/
theorem recovered_eq {A B R : Type*} [PartialOrder R]
    (D : A → A → R) (F : B → B → R) (send : A → B) (back : B → A) (a b : A)
    (forward : F (send a) (send b) ≤ D a b)
    (reverse : D (back (send a)) (back (send b)) ≤ F (send a) (send b))
    (ha : back (send a) = a) (hb : back (send b) = b) :
    F (send a) (send b) = D a b := by
  rw [ha, hb] at reverse
  exact le_antisymm forward reverse

namespace Diagonal

scoped instance qudit (ι : Type*) [Fintype ι] [DecidableEq ι] :
    QuantumState.Qudit (EuclideanSpace ℂ ι) where
  toNormedAddCommGroup := inferInstance
  toInnerProductSpace := inferInstance
  toCompleteSpace := inferInstance
  fg_top := (Module.Finite.of_basis (EuclideanSpace.basisFun ι ℂ).toBasis).fg_top

section Operators

variable {ι : Type*} [Fintype ι] [DecidableEq ι]

/-- A real spectrum in the standard basis of a complex Hilbert space. -/
def op (p : ι → ℝ) : QuantumState.L (EuclideanSpace ℂ ι) :=
  Matrix.toEuclideanLin (Matrix.diagonal (fun i => (p i : ℂ)))

theorem component (p : ι → ℝ) (x : EuclideanSpace ℂ ι) (i : ι) :
    op p x i = (p i : ℂ) * x i :=
  Matrix.mulVec_diagonal (fun j => (p j : ℂ)) (fun j => x j) i

theorem trace_op (p : ι → ℝ) : QuantumState.Tr (op p) = ((∑ i, p i : ℝ) : ℂ) := by
  change LinearMap.trace ℂ (EuclideanSpace ℂ ι) (op p) = _
  rw [op, Matrix.toEuclideanLin_eq_toLin_orthonormal, Matrix.trace_toLin_eq,
    Matrix.trace_diagonal, Complex.ofReal_sum]

theorem isDensity (p : ι → ℝ) (hp : ∀ i, 0 ≤ p i) (ht : (∑ i, p i) = 1) :
    QuantumState.IsDensity (op p) := by
  unfold QuantumState.IsDensity
  constructor
  · rw [op, Matrix.isPositive_toEuclideanLin_iff, Matrix.posSemidef_diagonal_iff]
    exact fun i => Complex.zero_le_real.mpr (hp i)
  · rw [trace_op, ht, Complex.ofReal_one]

/-- Support inclusion reverses the kernel order. This works even for zero eigenvalues. -/
theorem ker_le_iff (p q : ι → ℝ) :
    LinearMap.ker (op q) ≤ LinearMap.ker (op p) ↔ ∀ i, q i = 0 → p i = 0 := by
  constructor
  · intro h i hi
    let x : EuclideanSpace ℂ ι := WithLp.toLp 2 (fun j => if j = i then (1 : ℂ) else 0)
    have hx : op q x = 0 := by
      apply PiLp.ext
      intro j
      rw [component]
      change (q j : ℂ) * (if j = i then (1 : ℂ) else 0) = 0
      by_cases hj : j = i
      · rw [hj, hi, Complex.ofReal_zero, zero_mul]
      · rw [ite_eq_right hj, mul_zero]
    have hy : op p x = 0 := LinearMap.mem_ker.mp (h (LinearMap.mem_ker.mpr hx))
    have e := congrArg (fun z : EuclideanSpace ℂ ι => z i) hy
    change op p x i = 0 at e
    have hxi : x i = 1 := by
      change (if i = i then (1 : ℂ) else 0) = 1
      rw [ite_eq_left rfl]
    rw [component, hxi, mul_one] at e
    exact Complex.ofReal_eq_zero.mp e
  · intro h x hx
    have e := LinearMap.mem_ker.mp hx
    apply LinearMap.mem_ker.mpr
    apply PiLp.ext
    intro i
    have hi := congrArg (fun z : EuclideanSpace ℂ ι => z i) e
    change op q x i = 0 at hi
    rw [component] at hi
    change op p x i = 0
    rw [component]
    rcases mul_eq_zero.mp hi with hq | hz
    · rw [h i (Complex.ofReal_eq_zero.mp hq), Complex.ofReal_zero, zero_mul]
    · rw [hz, mul_zero]

/-- The ordinary real trace in the supported branch. Zero eigenvalues use Lean's total log. -/
def traceLog (p q : ι → ℝ) : ℝ :=
  (QuantumState.Tr
    (op p * (op (fun i => Real.log (p i)) - op (fun i => Real.log (q i))))).re

theorem traceLog_eq_sum (p q : ι → ℝ) :
    traceLog p q = ∑ i, p i * (Real.log (p i) - Real.log (q i)) := by
  have product :
      op p * (op (fun i => Real.log (p i)) - op (fun i => Real.log (q i))) =
        op (fun i => p i * (Real.log (p i) - Real.log (q i))) := by
    apply LinearMap.ext
    intro x
    apply PiLp.ext
    intro i
    simp only [mul_apply_eq_comp, component, LinearMap.sub_apply, PiLp.sub_apply,
      Complex.ofReal_mul, Complex.ofReal_sub, mul_assoc, sub_mul]
  rw [traceLog, product, trace_op, Complex.ofReal_re]

open scoped Classical in
/-- Diagonal Umegaki divergence for probability spectra, with explicit support failure. -/
def umegaki (p q : ι → ℝ) : ℝ≥0∞ :=
  if LinearMap.ker (op q) ≤ LinearMap.ker (op p) then ENNReal.ofReal (traceLog p q) else ∞

end Operators

section Laws

variable {ι : Type*} [MeasurableSpace ι]

def atoms (μ : Measure ι) (i : ι) : ℝ := μ.real {i}

variable [Fintype ι] [MeasurableSingletonClass ι]
variable (μ ν : Measure ι) [IsProbabilityMeasure μ] [IsProbabilityMeasure ν]

theorem atom_support_iff : (∀ i, atoms ν i = 0 → atoms μ i = 0) ↔ μ ≪ ν := by
  constructor
  · intro h s hs
    let t := Set.toFinite s
    have hsum : ∑ i ∈ t.toFinset, μ {i} = 0 := by
      apply Finset.sum_eq_zero
      intro i hi
      have his : i ∈ s := t.mem_toFinset.mp hi
      have hz : ν {i} = 0 := measure_mono_null (Set.singleton_subset_iff.mpr his) hs
      exact (measureReal_eq_zero_iff (measure_ne_top μ {i})).mp
        (h i ((measureReal_eq_zero_iff (measure_ne_top ν {i})).mpr hz))
    rw [sum_measure_singleton, t.coe_toFinset] at hsum
    exact hsum
  · intro h i hi
    exact (measureReal_eq_zero_iff (measure_ne_top μ {i})).mpr
      (h ((measureReal_eq_zero_iff (measure_ne_top ν {i})).mp hi))

variable [DecidableEq ι]

theorem density : QuantumState.IsDensity (op (atoms μ)) := by
  apply isDensity _ (fun _ => measureReal_nonneg)
  simp only [sum_measureReal_singleton, Finset.coe_univ, probReal_univ]

theorem support_iff :
    LinearMap.ker (op (atoms ν)) ≤ LinearMap.ker (op (atoms μ)) ↔ μ ≪ ν :=
  (ker_le_iff _ _).trans (atom_support_iff μ ν)

/-- Compute the logarithm only on atoms with positive input mass. -/
theorem traceLog_eq_integral (h : μ ≪ ν) :
    traceLog (atoms μ) (atoms ν) = ∫ i, llr μ ν i ∂μ := by
  rw [traceLog_eq_sum, integral_fintype (Integrable.of_finite (μ := μ) (f := llr μ ν))]
  apply Finset.sum_congr rfl
  intro i _
  simp only [atoms, smul_eq_mul]
  by_cases hi : μ.real {i} = 0
  · rw [hi, zero_mul, zero_mul]
  have hr := Measure.setIntegral_toReal_rnDeriv h {i}
  rw [integral_singleton, smul_eq_mul] at hr
  have hn := mul_ne_zero_iff.mp
    (show ν.real {i} * (μ.rnDeriv ν i).toReal ≠ 0 from fun hz => hi (hr.symm.trans hz))
  have hlog : Real.log (μ.real {i}) = Real.log (ν.real {i}) + llr μ ν i :=
    (congrArg Real.log hr.symm).trans (Real.log_mul hn.1 hn.2)
  rw [hlog, add_sub_cancel_left]

/-- The extended nonnegative coercion in the supported branch discards no negative value. -/
theorem traceLog_nonneg (h : μ ≪ ν) : 0 ≤ traceLog (atoms μ) (atoms ν) := by
  rw [traceLog_eq_integral μ ν h]
  have hpos := integral_llr_add_sub_measure_univ_nonneg h Integrable.of_finite
  rwa [probReal_univ, probReal_univ, add_sub_cancel_right] at hpos

/-- Exact equality in extended values, including mutually singular inputs. -/
theorem umegaki_eq_klDiv : umegaki (atoms μ) (atoms ν) = klDiv μ ν := by
  unfold umegaki
  by_cases h : μ ≪ ν
  · rw [ite_eq_left ((support_iff μ ν).mpr h), traceLog_eq_integral μ ν h,
      klDiv_of_ac_of_integrable h Integrable.of_finite, probReal_univ, probReal_univ,
      add_sub_cancel_right]
  · rw [ite_eq_right (fun e => h ((support_iff μ ν).mp e)), klDiv_of_not_ac h]

variable {ο : Type*} [MeasurableSpace ο] [Fintype ο] [DecidableEq ο]
  [MeasurableSingletonClass ο] (K : Kernel ι ο) [IsMarkovKernel K]

theorem data_processing :
    umegaki (atoms (K ∘ₘ μ)) (atoms (K ∘ₘ ν)) ≤ umegaki (atoms μ) (atoms ν) := by
  rw [umegaki_eq_klDiv, umegaki_eq_klDiv]
  exact klDiv_comp_right_le μ ν K

/-- One reverse kernel must reconstruct both inputs. No finiteness of divergence is needed. -/
theorem recovery (R : Kernel ο ι) [IsMarkovKernel R]
    (hμ : R ∘ₘ (K ∘ₘ μ) = μ) (hν : R ∘ₘ (K ∘ₘ ν) = ν) :
    umegaki (atoms (K ∘ₘ μ)) (atoms (K ∘ₘ ν)) = umegaki (atoms μ) (atoms ν) :=
  recovered_eq (fun x y : Measure ι => umegaki (atoms x) (atoms y))
    (fun x y : Measure ο => umegaki (atoms x) (atoms y))
    (fun x => K ∘ₘ x) (fun y => R ∘ₘ y) μ ν
    (data_processing μ ν K) (data_processing (K ∘ₘ μ) (K ∘ₘ ν) R) hμ hν

end Laws

/-- Two orthogonal pure states force the infinite branch. -/
theorem disjoint_infinite :
    umegaki (atoms (Measure.dirac true)) (atoms (Measure.dirac false)) = ∞ := by
  rw [umegaki_eq_klDiv]
  apply klDiv_of_not_ac
  intro h
  have hz : Measure.dirac false {true} = 0 :=
    (dirac_eq_zero_iff_notMem (a := false) (measurableSet_singleton true)).mpr (by simp)
  have he := h hz
  rw [Measure.dirac_apply_of_mem (Set.mem_singleton true)] at he
  exact one_ne_zero he

abbrev eraseBit : Kernel Bool Bool := Kernel.const Bool (Measure.dirac false)

/-- A constant channel loses all the input divergence, even on a finite alphabet. -/
theorem erasure_loss :
    umegaki (atoms (eraseBit ∘ₘ Measure.dirac true)) (atoms (eraseBit ∘ₘ Measure.dirac false)) <
      umegaki (atoms (Measure.dirac true)) (atoms (Measure.dirac false)) := by
  have he (b : Bool) : eraseBit ∘ₘ Measure.dirac b = Measure.dirac false := by
    rw [eraseBit, Measure.const_comp, measure_univ, one_smul]
  rw [he true, he false, disjoint_infinite, umegaki_eq_klDiv, klDiv_self]
  exact ENNReal.zero_lt_top

theorem erasure_no_recovery (R : Kernel Bool Bool) [IsMarkovKernel R] :
    ¬ (R ∘ₘ (eraseBit ∘ₘ Measure.dirac true) = Measure.dirac true ∧
      R ∘ₘ (eraseBit ∘ₘ Measure.dirac false) = Measure.dirac false) :=
  fun h => erasure_loss.ne (recovery (Measure.dirac true) (Measure.dirac false) eraseBit R h.1 h.2)

end Diagonal
end NyeStack.Intake
```
