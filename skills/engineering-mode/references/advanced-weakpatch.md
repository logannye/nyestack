# Gluing signed interval observations

The test function is continuously differentiable on the real line. A finite tree of adjacent intervals suffices if each piece is continuous through its endpoints and has integrable derivative on the interior. Internal boundary values must match. The operation is ordered multiplication in a complete real normed algebra.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.MeasureTheory.Integral.IntervalIntegral.IntegrationByParts
import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus
import Mathlib.Tactic.Abel
import Mathlib.Tactic.NormNum

/-! Signed observations on adjacent intervals. Cutting at a corner preserves the weak
    derivative precisely when the interior boundary contributions cancel. -/
noncomputable section
namespace NyeStack.WeakPatch
open MeasureTheory Set intervalIntegral
open scoped Interval

variable {a b c : ℝ} {A : Type*} [NormedRing A] [NormedAlgebra ℝ A] [CompleteSpace A]
variable {u v u' v' : ℝ → A}

/-- The receiver stores two half-open measurements with opposite signs. -/
def window {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    (f : ℝ → E) (l r : ℝ) (μ : Measure ℝ) : E :=
  (∫ x in Ioc l r, f x ∂μ) - ∫ x in Ioc r l, f x ∂μ

theorem signed {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    (f : ℝ → E) (l r : ℝ) (μ : Measure ℝ) :
    window f l r μ = ∫ x in l..r, f x ∂μ := rfl

theorem reverse {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    (f : ℝ → E) (l r : ℝ) (μ : Measure ℝ) : window f l r μ = -window f r l μ :=
  (neg_sub _ _).symm

theorem segment
    (hu : ∀ x ∈ [[a, b]], HasDerivAt u (u' x) x)
    (hv : ∀ x ∈ [[a, b]], HasDerivAt v (v' x) x)
    (hi : IntervalIntegrable u' volume a b) (hj : IntervalIntegrable v' volume a b) :
    window (fun x => u x * v' x) a b volume =
      u b * v b - u a * v a - window (fun x => u' x * v x) a b volume := by
  rw [signed, signed]
  exact integral_mul_deriv_eq_deriv_mul hu hv hi hj

theorem missingReverse :
    window (fun _ => (1 : ℝ)) 1 0 volume ≠ ∫ _ in Ioc (1 : ℝ) 0, (1 : ℝ) := by
  rw [signed, intervalIntegral.integral_const, Ioc_eq_empty (by norm_num : ¬(1 : ℝ) < 0)]
  norm_num

/-- Each leaf supplies a continuous piece with derivative on its interior.
    A join has the same value from either side but can have a corner. -/
inductive Pieces (f df : ℝ → A) : ℝ → ℝ → Prop
  | part {l r} (hc : ContinuousOn f [[l,r]])
      (hd : ∀ x ∈ Ioo (min l r) (max l r), HasDerivAt f (df x) x)
      (hi : IntervalIntegrable df volume l r) : Pieces f df l r
  | join {l m r} : Pieces f df l m → Pieces f df m r → Pieces f df l r

theorem patch (h : Pieces u u' a b)
    (hv : ∀ x, HasDerivAt v (v' x) x) (hc : Continuous v') :
    IntervalIntegrable (fun x => u x * v' x) volume a b ∧
    IntervalIntegrable (fun x => u' x * v x) volume a b ∧
    window (fun x => u x * v' x) a b volume =
      u b * v b - u a * v a - window (fun x => u' x * v x) a b volume := by
  have cv : Continuous v := continuous_iff_continuousAt.mpr (fun x => (hv x).continuousAt)
  simp only [signed]
  induction h with
  | @part l r h d i =>
    have j : IntervalIntegrable v' volume l r := hc.intervalIntegrable l r
    exact ⟨j.continuousOn_mul h, i.mul_continuousOn cv.continuousOn,
      integral_mul_deriv_eq_deriv_mul_of_hasDerivAt h cv.continuousOn d (fun x _ => hv x) i j⟩
  | join _ _ h k =>
    refine ⟨h.1.trans k.1,h.2.1.trans k.2.1,?_⟩
    rw [← integral_add_adjacent_intervals h.1 k.1,
      ← integral_add_adjacent_intervals h.2.1 k.2.1, h.2.2, k.2.2]
    abel

theorem weak (h : Pieces u u' a b) (ha : u a = 0) (hb : u b = 0)
    (hv : ∀ x, HasDerivAt v (v' x) x) (hc : Continuous v') :
    window (fun x => u x * v' x) a b volume = -window (fun x => u' x * v x) a b volume := by
  rw [(patch h hv hc).2.2, ha, hb, zero_mul, zero_mul, sub_zero, zero_sub]

omit [NormedAlgebra ℝ A] [CompleteSpace A] in
/-- If the traces disagree, the missing jump remains visible to the constant test. -/
theorem jump (l r : A) :
    (∀ z : A, l * z - r * z = 0) ↔ l = r := by
  constructor
  · intro h
    simpa using sub_eq_zero.mp (h 1)
  · intro e z
    rw [e, sub_self]

theorem lostJump : ¬∀ z : ℝ, (0 : ℝ) * z - 1 * z = 0 :=
  fun h => zero_ne_one ((jump _ _).mp h)

def roof (x : ℝ) := 1 - |x|
def incline (x : ℝ) : ℝ := if x < 0 then 1 else -1

theorem corners : Pieces roof incline (-1) 1 := by
  have h : Continuous roof := continuous_const.sub continuous_id.abs
  apply Pieces.join (m := 0)
  · refine Pieces.part h.continuousOn ?_ ?_
    · intro x hx
      have hx' : x < 0 := by simpa using hx.2
      rw [incline, ite_eq_left hx']
      apply ((hasDerivAt_id' x).const_add (1 : ℝ)).congr_of_eventuallyEq
      filter_upwards [gt_mem_nhds hx'] with y hy
      simp [roof, abs_of_neg hy]
    · apply (intervalIntegrable_const (c := (1 : ℝ))).congr_uIoo
      intro x hx
      rw [uIoo_of_le (by norm_num : (-1 : ℝ) ≤ 0)] at hx
      exact (ite_eq_left hx.2).symm
  · refine Pieces.part h.continuousOn ?_ ?_
    · intro x hx
      have hx' : 0 < x := by simpa using hx.1
      rw [incline, ite_eq_right (not_lt.mpr hx'.le)]
      apply ((hasDerivAt_id' x).const_sub (1 : ℝ)).congr_of_eventuallyEq
      filter_upwards [lt_mem_nhds hx'] with y hy
      simp [roof, abs_of_pos hy]
    · apply (intervalIntegrable_const (c := (-1 : ℝ))).congr_uIoo
      intro x hx
      rw [uIoo_of_le (by norm_num : (0 : ℝ) ≤ 1)] at hx
      exact (ite_eq_right (not_lt.mpr hx.1.le)).symm

theorem roofIdentity {φ ψ : ℝ → ℝ} (hv : ∀ x, HasDerivAt φ (ψ x) x) (hc : Continuous ψ) :
    (∫ x in (-1 : ℝ)..1, roof x * ψ x) = -(∫ x in (-1 : ℝ)..1, incline x * φ x) :=
  weak corners (by norm_num [roof]) (by norm_num [roof]) hv hc

end NyeStack.WeakPatch
```
