# Critical concentration on an interval

This resolves the weak-derivative and integral reading of the original rational tent example on minus one to one. No PDE compactness theorem or strong convergence is assumed.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import TentEnergy
import Mathlib.Analysis.Calculus.Deriv.Pow
import Mathlib.MeasureTheory.Integral.IntervalIntegral.IntegrationByParts
import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.FunProp
import Mathlib.Tactic.NormNum

/-! Identify an existing ratio calculation with weak differentiation on a real interval.
    The test class includes all smooth compactly supported functions. No distributional
    derivative or limiting passage is assumed at the three corner points. -/
noncomputable section
namespace NyeStack.AffineTent
open MeasureTheory Set intervalIntegral

def value (r s x : ℝ) := s * max (r - |x|) 0
def slope (r s x : ℝ) : ℝ :=
  if -r < x ∧ x < 0 then s else if 0 < x ∧ x < r then -s else 0

/-- Gluing integrable formulas with matching values off the endpoints. -/
theorem pieces {a b c d e : ℝ} (ab : a ≤ b) (bc : b ≤ c) (cd : c ≤ d) (de : d ≤ e)
    {f l m : ℝ → ℝ} (hl : Continuous l) (hm : Continuous m)
    (q : EqOn f (fun _ => 0) (Ioo a b)) (u : EqOn f l (Ioo b c))
    (v : EqOn f m (Ioo c d)) (z : EqOn f (fun _ => 0) (Ioo d e)) :
    (∫ x in a..e, f x) = (∫ x in b..c, l x) + ∫ x in c..d, m x := by
  rw [← uIoo_of_le ab] at q
  rw [← uIoo_of_le bc] at u
  rw [← uIoo_of_le cd] at v
  rw [← uIoo_of_le de] at z
  have i₀ := (intervalIntegrable_const (μ := volume) (c := (0 : ℝ))).congr_uIoo q.symm
  have i₁ := (hl.intervalIntegrable _ _).congr_uIoo (μ := volume) u.symm
  have i₂ := (hm.intervalIntegrable _ _).congr_uIoo (μ := volume) v.symm
  have i₃ := (intervalIntegrable_const (μ := volume) (c := (0 : ℝ))).congr_uIoo z.symm
  rw [← integral_add_adjacent_intervals (i₀.trans i₁) (i₂.trans i₃),
    ← integral_add_adjacent_intervals i₀ i₁, ← integral_add_adjacent_intervals i₂ i₃,
    integral_congr_uIoo q,integral_congr_uIoo u,integral_congr_uIoo v,integral_congr_uIoo z]
  simp

variable {r : ℝ} (hr : 0 < r) (h1 : r ≤ 1) (s : ℝ)
include hr h1

theorem localize (F : ℝ → ℝ → ℝ → ℝ) (empty : ∀ x, F x 0 0 = 0)
    (left : Continuous fun x => F x (s * (x + r)) s)
    (right : Continuous fun x => F x (s * (r - x)) (-s)) :
    (∫ x in (-1 : ℝ)..1, F x (value r s x) (slope r s x)) =
      (∫ x in -r..0, F x (s * (x + r)) s) + ∫ x in (0 : ℝ)..r, F x (s * (r - x)) (-s) := by
  apply pieces (neg_le_neg h1) (neg_nonpos.mpr hr.le) hr.le h1 left right
  · intro x hx
    obtain ⟨_,h⟩ := hx
    have a : x < 0 := by linarith
    simp [value, slope, abs_of_neg a, max_eq_right (by linarith : r + x ≤ 0),
      not_lt.mpr h.le, not_lt.mpr a.le, empty]
  · intro x hx
    obtain ⟨b,c⟩ := hx
    simp [value, slope, abs_of_neg c, max_eq_left (by linarith : 0 ≤ x + r),
      sub_neg_eq_add, add_comm r x, b, c]
  · intro x hx
    obtain ⟨b,c⟩ := hx
    simp [value, slope, abs_of_pos b, max_eq_left (sub_nonneg.mpr c.le), not_lt.mpr b.le,b,c]
  · intro x hx
    obtain ⟨h,_⟩ := hx
    have a : 0 < x := by linarith
    simp [value, slope, abs_of_pos a, max_eq_right (sub_nonpos.mpr h.le),
      not_lt.mpr h.le, not_lt.mpr a.le, empty]

theorem energy :
    (∫ x in (-1 : ℝ)..1, slope r s x ^ 2) = 2 * r * s ^ 2 := by
  rw [localize hr h1 s (fun _ _ v => v ^ 2) (by simp) continuous_const continuous_const]
  rw [intervalIntegral.integral_const,intervalIntegral.integral_const,smul_eq_mul,smul_eq_mul]
  ring

theorem mass :
    (∫ x in (-1 : ℝ)..1, value r s x ^ 2) = 2 * r ^ 3 * s ^ 2 / 3 := by
  rw [localize hr h1 s (fun _ u _ => u ^ 2) (by simp) (by fun_prop) (by fun_prop)]
  have l : ∀ x ∈ uIcc (-r) 0, HasDerivAt (fun x => s^2 * (x+r)^3 / 3)
      ((s * (x+r))^2) x := by
    intro x _
    convert (((((hasDerivAt_id' x).add_const r).pow 3).const_mul (s^2)).div_const 3) using 1
    ring
  have k : ∀ x ∈ uIcc 0 r, HasDerivAt (fun x => -(s^2) * (r-x)^3 / 3)
      ((s * (r-x))^2) x := by
    intro x _
    convert (((((hasDerivAt_id' x).const_sub r).pow 3).const_mul (-(s^2))).div_const 3) using 1
    ring
  have cl : Continuous (fun x => (s * (x+r))^2) := by fun_prop
  have ck : Continuous (fun x => (s * (r-x))^2) := by fun_prop
  rw [integral_eq_sub_of_hasDerivAt l (cl.intervalIntegrable _ _),
      integral_eq_sub_of_hasDerivAt k (ck.intervalIntegrable _ _)]
  ring

/-- Matching the two traces at zero cancels the interior boundary term.
    At the two outer corners the values are zero. -/
theorem weak (φ ψ : ℝ → ℝ) (hφ : ∀ x, HasDerivAt φ (ψ x) x) (hψ : Continuous ψ) :
    (∫ x in (-1 : ℝ)..1, value r s x * ψ x) =
      -(∫ x in (-1 : ℝ)..1, slope r s x * φ x) := by
  have c : Continuous φ := continuous_iff_continuousAt.mpr fun x => (hφ x).continuousAt
  have l (x : ℝ) : HasDerivAt (fun x => s * (x + r)) s x := by
    simpa using ((hasDerivAt_id' x).add_const r).const_mul s
  have k (x : ℝ) : HasDerivAt (fun x => s * (r - x)) (-s) x := by
    simpa using ((hasDerivAt_id' x).const_sub r).const_mul s
  rw [localize hr h1 s (fun x u _ => u * ψ x) (by simp) (by fun_prop) (by fun_prop),
    localize hr h1 s (fun x _ v => v * φ x) (by simp) (by fun_prop) (by fun_prop)]
  rw [integral_mul_deriv_eq_deriv_mul (a := -r) (b := 0) (u' := fun _ => s)
    (v' := ψ) (fun x _ => l x) (fun x _ => hφ x) intervalIntegrable_const (hψ.intervalIntegrable _ _),
    integral_mul_deriv_eq_deriv_mul (a := 0) (b := r) (u' := fun _ => -s)
    (v' := ψ) (fun x _ => k x) (fun x _ => hφ x) intervalIntegrable_const (hψ.intervalIntegrable _ _)]
  ring

omit hr h1 in
theorem missingSign :
    (∫ x in (-1 : ℝ)..1, value 1 1 x * 0) ≠
      -(∫ x in (-1 : ℝ)..1, |slope 1 1 x| * 1) := by
  rw [localize (r := 1) zero_lt_one le_rfl 1 (fun _ _ v => |v| * 1)
    (by simp) continuous_const continuous_const]
  norm_num [intervalIntegral.integral_const]

omit hr h1 in
theorem height (w h : ℝ) (hw : 0 < w) (x : ℝ) :
    value (1/w) (w/h) x = max (1 - w*|x|) 0 / h := by
  unfold value
  rw [div_mul_eq_mul_div, mul_max_of_nonneg _ _ hw.le, mul_zero, mul_sub,
    mul_one_div_cancel hw.ne']

def readRatio (x : TentEnergy.Ratio) : ℝ := x.1 / (x.2 : ℝ)

omit hr h1 in
theorem readback (w h : ℕ) (hw : 0 < w) (hh : 0 < h) :
    let r := 1 / (w : ℝ)
    let s := (w : ℝ) / h
    (∫ x in (-1 : ℝ)..1, value r s x ^ 2) = readRatio (TentEnergy.mass w h) ∧
    (∫ x in (-1 : ℝ)..1, slope r s x ^ 2) = readRatio (TentEnergy.energy w h) := by
  have pw : (1 : ℝ) ≤ w := by exact_mod_cast hw
  have hr' : (0 : ℝ) < 1 / w := by positivity
  have rb : (1 : ℝ) / w ≤ 1 := (div_le_self (by norm_num) pw)
  dsimp only
  rw [mass hr' rb, energy hr' rb]
  norm_num [readRatio,TentEnergy.mass,TentEnergy.energy,TentEnergy.slopePart,TentEnergy.massPart]
  constructor <;> field_simp

omit hr h1 in
theorem critical (m : ℕ) (hm : 0 < m) :
    (∫ x in (-1 : ℝ)..1, slope (1 / ((m*m : ℕ) : ℝ)) (((m*m : ℕ) : ℝ) / m) x ^ 2) = 2 := by
  rw [(readback (m*m) m (Nat.mul_pos hm hm) hm).2]
  obtain ⟨hd,he⟩ := TentEnergy.exactEnergy m hm
  unfold readRatio
  rw [he, Nat.cast_mul, Nat.cast_ofNat]
  exact mul_div_cancel_right₀ _ (Nat.cast_ne_zero.mpr hd.ne')

/- A direct route does not use the rational critical identity. -/
omit hr h1 in
theorem direct (m : ℕ) (hm : 0 < m) :
    (∫ x in (-1 : ℝ)..1, slope (1 / ((m*m : ℕ) : ℝ)) (((m*m : ℕ) : ℝ) / m) x ^ 2) = 2 := by
  have pw : (1 : ℝ) ≤ ((m*m : ℕ) : ℝ) := by exact_mod_cast Nat.mul_pos hm hm
  rw [energy (by positivity) (div_le_self (by norm_num) pw), Nat.cast_mul]
  field_simp

end NyeStack.AffineTent
```
