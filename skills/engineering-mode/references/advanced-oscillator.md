# Hermite eigenfunctions

Dimensionless coordinate, energies in units of ℏω. Use the probabilists’ Hermite polynomials times exp of minus x² over four. The graph on real L² classes uses twice continuously differentiable representatives with square-integrable image. Closedness, self-adjointness and spectral completeness remain open.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Analysis.SpecialFunctions.Gaussian.GaussianIntegral
import Mathlib.MeasureTheory.Function.LpSpace.Basic
import Mathlib.Algebra.Polynomial.Inductions
import Mathlib.Algebra.Polynomial.Monic
import Mathlib.Algebra.Polynomial.Roots
import Mathlib.RingTheory.Polynomial.Hermite.Gaussian
import Mathlib.Analysis.Calculus.Deriv.Polynomial
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.LinearCombination

/-! Dimensionless coordinate x, energy measured in units of ℏω.
    Use the probabilists' Hermite polynomials, so H = −d²/dx² + x²/4.
    The classical graph acts on real L² classes with C² representatives.
    The argument does not specify a closed operator or infer exhaustion of the L² spectrum. -/
namespace NyeStack.Oscillator
noncomputable section
open Polynomial Real

theorem hermiteEquation (n : ℕ) :
    derivative (derivative (hermite n)) = X * derivative (hermite n) - (n:ℤ[X]) * hermite n := by
  have h := derivative_hermite_add_one n
  rw [hermite_succ,derivative_sub,derivative_mul,derivative_X,one_mul] at h
  linear_combination -h

def gaussian (x : ℝ) := exp (-(x^2/4))
def state (n : ℕ) (x : ℝ) := aeval x (hermite n) * gaussian x
def op (ψ : ℝ → ℝ) (x : ℝ) := -deriv (deriv ψ) x + (x^2/4)*ψ x

theorem slope (x : ℝ) : HasDerivAt gaussian ((-x/2) * gaussian x) x := by
  convert (((hasDerivAt_id' x).pow 2).div_const 4).neg.exp using 1
  all_goals try rfl
  dsimp [gaussian]
  ring

theorem first (n : ℕ) (x : ℝ) :
    HasDerivAt (state n)
      ((aeval x (derivative (hermite n)) - (x/2) * aeval x (hermite n))*gaussian x) x := by
  convert ((hermite n).hasDerivAt_aeval x).mul (slope x) using 1
  · rfl
  ring

theorem eigen (n : ℕ) (x : ℝ) : op (state n) x = (n + (1:ℝ)/2) * state n x := by
  have e : deriv (state n) = (fun t =>
      (aeval t (derivative (hermite n)) - t/2 * aeval t (hermite n)) * gaussian t) :=
    funext fun t => (first n t).deriv
  have second := (((derivative (hermite n)).hasDerivAt_aeval x).sub
    (((hasDerivAt_id' x).div_const 2).mul ((hermite n).hasDerivAt_aeval x))).mul (slope x)
  unfold op
  rw [e]
  erw [second.deriv]
  rw [hermiteEquation, map_sub, map_mul, map_mul, aeval_X, map_natCast]
  simp only [state,Pi.mul_apply,Pi.sub_apply]
  ring

theorem nonzero (n : ℕ) : ∃ x, state n x ≠ 0 := by
  by_contra! h
  apply (Monic.map (algebraMap ℤ ℝ) (hermite_monic n)).ne_zero
  apply Polynomial.funext
  intro x
  have eq : aeval x (hermite n) = 0 :=
    (mul_eq_zero.mp (h x)).resolve_right (exp_pos _).ne'
  rw [eval_zero,eval_map]
  exact eq

theorem ground : op (state 0) 0 = 1/2 ∧ state 0 0 = 1 := by
  rw [eigen]
  norm_num [state,gaussian]

theorem distinct :
    ¬ ∀ x, op (state 1) x = (1/2) * state 1 x := by
  intro h
  obtain ⟨x,hx⟩ := nonzero 1
  have eq := h x
  rw [eigen,Nat.cast_one] at eq
  apply hx
  linarith

open MeasureTheory

/-- The classical C² graph on real L² classes. A representative and its
    differential expression must both have finite square integral. -/
def Graph (u v : Lp ℝ 2 (volume : Measure ℝ)) : Prop :=
  ∃ (f : ℝ → ℝ) (_ : ContDiff ℝ 2 f) (hf : MemLp f 2 volume)
      (hg : MemLp (op f) 2 volume), hf.toLp f = u ∧ hg.toLp (op f) = v

theorem singleValued {u v w} (h : Graph u v) (k : Graph u w) : v = w := by
  obtain ⟨f, cf, hf, af, rfl, rfl⟩ := h
  obtain ⟨g, cg, hg, ag, same, rfl⟩ := k
  have eq := Measure.eq_of_ae_eq ((hg.toLp_eq_toLp_iff hf).mp same) cg.continuous cf.continuous
  subst g
  rfl

theorem smooth (n : ℕ) : ContDiff ℝ 2 (state n) := by
  have a (p : ℤ[X]) : ContDiff ℝ 2 (fun x : ℝ => aeval x p) := by
    induction p using Polynomial.induction_on' with
    | add p q ih jh => simpa only [map_add] using ih.add jh
    | monomial n a =>
      simp only [aeval_monomial]
      exact contDiff_const.mul (contDiff_id.pow _)
  exact (a _).mul (contDiff_exp.comp ((contDiff_id.pow 2).div_const 4).neg)

theorem weighted (p : ℝ[X]) :
    Integrable (fun x : ℝ => p.eval x * exp (-(1/2) * x^2)) volume := by
  induction p using Polynomial.induction_on' with
  | add p q hp hq =>
    simpa only [eval_add, add_mul, Pi.add_def] using hp.add hq
  | monomial n a =>
    have h := integrable_rpow_mul_exp_neg_mul_sq (b := 1/2) (by norm_num)
      (s := (n : ℝ)) (by have := Nat.cast_nonneg (α := ℝ) n; linarith)
    simpa only [eval_monomial, Real.rpow_natCast, mul_assoc] using h.const_mul a

theorem square (n : ℕ) : MemLp (state n) 2 volume := by
  refine (memLp_norm_rpow_iff (p := 2) (q := 2) (smooth n).continuous.aestronglyMeasurable
    two_ne_zero ENNReal.ofNat_ne_top).mp ?_
  rw [ENNReal.div_self two_ne_zero ENNReal.ofNat_ne_top, memLp_one_iff_integrable]
  have h := weighted (((hermite n).map (algebraMap ℤ ℝ))^2)
  convert h using 1
  ext x
  simp only [ENNReal.toReal_ofNat, Real.norm_eq_abs, Real.rpow_two, sq_abs, state, gaussian,
    mul_pow, eval_pow, eval_map, ← Real.exp_natCast_mul]
  congr 2
  push_cast
  ring

def level (n : ℕ) := (square n).toLp (state n)

theorem finiteEnergy (n : ℕ) : Graph (level n) ((n + (1:ℝ)/2) • level n) := by
  have eq : op (state n) = (n + (1:ℝ)/2) • state n := funext (eigen n)
  have integrable : MemLp (op (state n)) 2 volume := by
    rw [eq]
    exact (square n).const_smul _
  refine ⟨state n, smooth n, square n, integrable, rfl, ?_⟩
  simp only [eq, level]
  exact MemLp.toLp_const_smul _ (square n)

theorem genuine (n : ℕ) : level n ≠ 0 := by
  intro same
  have hz : MemLp (0 : ℝ → ℝ) 2 volume := MemLp.zero
  have ae := ((square n).toLp_eq_toLp_iff hz).mp (same.trans hz.toLp_zero.symm)
  obtain ⟨x, hx⟩ := nonzero n
  exact hx (congrFun (Measure.eq_of_ae_eq ae (smooth n).continuous continuous_zero) x)

theorem uniqueLevel (n : ℕ) (a : ℝ) (h : Graph (level n) (a • level n)) :
    a = n + (1:ℝ)/2 :=
  (smul_left_injective ℝ (genuine n)) (singleValued h (finiteEnergy n))

theorem gap : ¬ Graph (level 1) ((1/2 : ℝ) • level 1) := by
  intro h
  have := uniqueLevel 1 _ h
  norm_num at this

end
end NyeStack.Oscillator
```
