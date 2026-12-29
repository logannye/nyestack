# Finite stochastic dynamics

Homogeneous discrete time with stochastic rows. The result concerns stationarity. Periodic trajectories need a separate analysis.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.LinearAlgebra.Matrix.ToLinearEquiv
import Mathlib.Analysis.Convex.Extrema
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

/-! Finite homogeneous chain. Rows are starting states, one step is one clock tick.
    No irreducibility hypothesis is needed to construct a stationary probability. -/
namespace NyeStack.FiniteChain
open Finset Matrix Relation
noncomputable section
variable {S : Type*} [Fintype S]

structure Chain (S : Type*) [Fintype S] where
  P : Matrix S S ℝ
  positive : ∀ i j, 0 ≤ P i j
  row : ∀ i, ∑ j, P i j = 1

variable (C : Chain S)

def Irreducible := ∀ i j, ReflTransGen (fun u v => 0 < C.P u v) i j

def Fixed (v : S → ℝ) := ∀ j, ∑ i, C.P i j * v i = v j

def Stationary (p : S → ℝ) := (∀ j, 0 ≤ p j) ∧ ∑ j, p j = 1 ∧ Fixed C p

theorem conserve (v : S → ℝ) : ∑ j, ∑ i, C.P i j * v i = ∑ i, v i := by
  rw [sum_comm]
  simp [← sum_mul, C.row]

theorem magnitude {v : S → ℝ} (h : Fixed C v) : Fixed C (fun i => |v i|) := by
  have bound : ∀ j ∈ (univ : Finset S), |v j| ≤ ∑ i, C.P i j * |v i| := by
    intro j _
    calc
      |v j| = |∑ i, C.P i j * v i| := congrArg abs (h j).symm
      _ ≤ ∑ i, |C.P i j * v i| := abs_sum_le_sum_abs _ _
      _ = _ := sum_congr rfl fun i _ => by rw [abs_mul, abs_of_nonneg (C.positive i j)]
  intro j
  exact ((sum_eq_sum_iff_of_le bound).mp (conserve C (fun i => |v i|)).symm j
    (mem_univ _)).symm

theorem vector [Nonempty S] : ∃ v ≠ (0 : S → ℝ), Fixed C v := by
  classical
  have singular : (C.P - 1).det = 0 := by
    apply exists_mulVec_eq_zero_iff.mp
    refine ⟨fun _ => 1, ?_, ?_⟩
    · obtain ⟨j⟩ := ‹Nonempty S›
      exact fun h => one_ne_zero (congrFun h j)
    rw [sub_mulVec, one_mulVec, sub_eq_zero]
    ext i
    simp [mulVec, dotProduct, C.row]
  obtain ⟨v,hv,e⟩ := exists_mulVec_eq_zero_iff.mpr
    ((det_transpose (C.P - 1)).trans singular)
  rw [transpose_sub, transpose_one, sub_mulVec, one_mulVec, sub_eq_zero] at e
  exact ⟨v,hv,fun j => congrFun e j⟩

theorem existence [Nonempty S] : ∃ p, Stationary C p := by
  obtain ⟨v,hv,e⟩ := vector C
  have pos : 0 < ∑ i, |v i| := by
    apply sum_pos'
    · exact fun i _ => abs_nonneg _
    by_contra! h
    exact hv (funext fun i => abs_nonpos_iff.mp (h i (mem_univ i)))
  refine ⟨fun i => |v i| / ∑ j, |v j|, fun i => div_nonneg (abs_nonneg _) pos.le,
    ?_, ?_⟩
  · simp only [div_eq_mul_inv, ← sum_mul]
    exact mul_inv_cancel₀ pos.ne'
  intro j
  simp only [div_eq_mul_inv, ← mul_assoc, ← sum_mul]
  exact congrArg (· * (∑ i, |v i|)⁻¹) (magnitude C e j)

/-- A zero of a fixed signed vector forces every predecessor's magnitude to vanish. -/
theorem full (h : Irreducible C) {v : S → ℝ} (hv : Fixed C v) {j : S} (e : v j = 0) :
    ∀ i, v i = 0 := by
  intro i
  induction h i j with
  | refl => exact e
  | @tail b c _ edge ih =>
    apply ih
    have term := single_le_sum (f := fun k => C.P k c * |v k|)
      (fun k _ => mul_nonneg (C.positive k c) (abs_nonneg _)) (mem_univ b)
    have upper := term.trans_eq (magnitude C hv c)
    simp only [e, abs_zero] at upper
    by_contra nz
    exact (mul_pos edge (abs_pos.mpr nz)).not_ge upper

theorem stationaryUnique [Nonempty S] (h : Irreducible C) :
    ∃! p, Stationary C p := by
  obtain ⟨p, hn, hp, fp⟩ := existence C
  refine ⟨p,⟨hn, hp, fp⟩,?_⟩
  intro r hr
  obtain ⟨j⟩ := ‹Nonempty S›
  have nz : p j ≠ 0 := by
    intro e
    simp [full C h fp e] at hp
  have multiple (v : S → ℝ) (hv : Stationary C v) : v = p := by
    let k := v j / p j
    have sub : Fixed C (fun i => v i - k * p i) := by
      intro a
      simp only [mul_sub, sum_sub_distrib, hv.2.2 a, mul_left_comm (C.P _ a) k,
        ← mul_sum, fp a]
    have atJ : v j - k * p j = 0 := by rw [show k = v j / p j from rfl,
      div_mul_cancel₀ _ nz, sub_self]
    have scale (i : S) : v i = k * p i := sub_eq_zero.mp (full C h sub atJ i)
    have ek := hv.2.1
    simp only [scale, ← mul_sum, hp, mul_one] at ek
    exact funext fun i => by rw [scale, ek, one_mul]
  exact multiple r hr

def flip : Chain Bool where
  P i j := if i = j then 0 else 1
  positive _ _ := by split <;> simp
  row i := by cases i <;> simp

theorem periodic :
    (∃! p, Stationary flip p) ∧
    (∀ i, flip.P i i = 0 ∧ (flip.P * flip.P) i i = 1) := by
  constructor
  · apply stationaryUnique
    intro i j
    by_cases e : i = j
    · exact e ▸ ReflTransGen.refl
    exact ReflTransGen.single (by simp [flip, e])
  · intro i; rw [Matrix.mul_apply]; cases i <;> norm_num [flip]

end
end NyeStack.FiniteChain
```
