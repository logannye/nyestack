# Accumulation of local errors

All bounds concern exact analysis of the stated numerical model. A machine implementation must meet the step contract. The integer rounding example covers its displayed binade only.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Analysis.ODE.DiscreteGronwall
import Mathlib.Analysis.Calculus.MeanValue
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.GCongr

/-! Both discretization and relative rounding errors satisfy a one-sided
    recurrence. Restrict the calculation to the actual steps up to the horizon. -/
namespace NyeStack.Propagation
open Set

theorem propagate {e : ℕ → ℝ} {b c : ℝ} {n : ℕ}
    (hb : 0 ≤ b) (hc : 0 ≤ c) (e0 : e 0 = 0) (h : ∀ i, 0 ≤ e i)
    (step : ∀ i, i < n → e (i+1) ≤ (1+c) * e i + b) :
    e n ≤ n * b * Real.exp (n * c) := by
  have stop (i : ℕ) (_ : i ≥ 0) :
      e (min (i+1) n) ≤ (1+c) * e (min i n) + b := by
    rcases lt_or_ge i n with lt | ge
    · rw [min_eq_left lt, min_eq_left lt.le]
      exact step _ lt
    rw [min_eq_right (ge.trans (Nat.le_succ i)), min_eq_right ge]
    nlinarith [h n]
  have H := discrete_gronwall (u := fun i => e (min i n)) (b := fun _ => b)
    (c := fun _ => c) (h _) stop (fun _ _ => hc) (fun _ _ => hb) (Nat.zero_le n)
  simpa [e0] using H

section Euler
variable {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]

theorem defect {x v a : ℝ → E} {t h B : ℝ} (hh : 0 ≤ h) (hb : 0 ≤ B)
    (dx : ∀ s ∈ Icc t (t+h), HasDerivAt x (v s) s)
    (dv : ∀ s ∈ Icc t (t+h), HasDerivAt v (a s) s)
    (dd : ∀ s ∈ Icc t (t+h), ‖a s‖ ≤ B) :
    ‖x (t+h) - (x t + h • v t)‖ ≤ B * h^2 := by
  have bound (s : ℝ) (hs : s ∈ Ico t (t+h)) : ‖v s - v t‖ ≤ B * h := by
    have part := norm_image_sub_le_of_norm_deriv_le_segment' (f := v) (f' := a)
      (fun u hu => (dv u hu).hasDerivWithinAt)
      (fun u hu => dd u (Ico_subset_Icc_self hu)) s (Ico_subset_Icc_self hs)
    exact part.trans (mul_le_mul_of_nonneg_left (by linarith [hs.2]) hb)
  let g := fun s => x s - (s - t) • v t
  have dg (s : ℝ) (hs : s ∈ Icc t (t+h)) : HasDerivAt g (v s - v t) s := by
    have part := (dx s hs).sub (((hasDerivAt_id' s).sub_const t).smul_const (v t))
    rw [one_smul] at part
    exact part
  have H := norm_image_sub_le_of_norm_deriv_le_segment' (f := g) (f' := fun s => v s - v t)
    (fun u hu => (dg u hu).hasDerivWithinAt) bound (t+h) ⟨by linarith,le_rfl⟩
  simp only [g, add_sub_cancel_left, sub_self, zero_smul, sub_zero] at H
  rwa [sub_add_eq_sub_sub, sub_right_comm, pow_two, ← mul_assoc]

def iterate (F : ℝ → E → E) (h : ℝ) (y : E) : ℕ → E
  | 0 => y
  | i+1 => let z := iterate F h y i; z + h • F (i * h) z

theorem euler {x v a : ℝ → E} {F : ℝ → E → E} {h B L : ℝ} {n : ℕ}
    (hh : 0 ≤ h) (hb : 0 ≤ B) (hl : 0 ≤ L)
    (dx : ∀ t ∈ Icc 0 (n*h), HasDerivAt x (v t) t)
    (dv : ∀ t ∈ Icc 0 (n*h), HasDerivAt v (a t) t)
    (dd : ∀ t ∈ Icc 0 (n*h), ‖a t‖ ≤ B)
    (ode : ∀ t ∈ Icc 0 (n*h), v t = F t (x t))
    (lip : ∀ t ∈ Icc 0 (n*h), ∀ y z, ‖F t y - F t z‖ ≤ L * ‖y - z‖) :
    ‖x (n*h) - iterate F h (x 0) n‖ ≤ (n*h) * B * h * Real.exp (L * (n*h)) := by
  let y := iterate F h (x 0)
  have est := propagate (e := fun i => ‖x (i*h) - y i‖) (n := n)
    (b := B * h^2) (c := h * L) (by positivity) (by positivity)
    (by simp [y, iterate]) (fun i => norm_nonneg _)
  have step (i : ℕ) (hi : i < n) :
      ‖x (↑(i+1) * h) - y (i+1)‖ ≤ (1 + h*L) * ‖x (i*h) - y i‖ + B * h^2 := by
    let t := (i:ℝ) * h
    have hi' : (↑i : ℝ) + 1 ≤ n := by exact_mod_cast hi
    have seg : Icc t (t+h) ⊆ Icc 0 (n*h) := Icc_subset_Icc
      (by unfold t; positivity) (by unfold t; nlinarith)
    have ht := seg (left_mem_Icc.mpr (by linarith))
    have err := defect hh hb (fun s hs => dx s (seg hs)) (fun s hs => dv s (seg hs))
      (fun s hs => dd s (seg hs))
    rw [ode _ ht] at err
    rw [Nat.cast_add, Nat.cast_one, add_mul, one_mul]
    change ‖x (t+h) - (y i + h • F t (y i))‖ ≤ _
    refine (norm_sub_le_norm_sub_add_norm_sub _ (x t + h • F t (x t)) _).trans ?_
    rw [add_sub_add_comm, ← smul_sub]
    have fac := mul_le_mul_of_nonneg_left (lip t ht (x t) (y i)) hh
    have bd := norm_add_le (x t - y i) (h • (F t (x t) - F t (y i)))
    rw [norm_smul, Real.norm_of_nonneg hh] at bd
    change _ ≤ (1 + h*L) * ‖x t - y i‖ + _
    linarith
  convert est step using 1
  rw [show L * (↑n*h) = ↑n * (h*L) by ring]
  ring
end Euler

/-- Relative error per addition on the executed path. The bound B concerns
    exact prefix sums, even for input with severe cancellation. -/
theorem summation {s r x : ℕ → ℝ} {n : ℕ} {B ε : ℝ}
    (hb : 0 ≤ B) (he : 0 ≤ ε) (same : s 0 = r 0)
    (partialBound : ∀ i, i < n → |s (i+1)| ≤ B)
    (exactSum : ∀ i, i < n → s (i+1) = s i + x i)
    (rounding : ∀ i, i < n → |r (i+1) - (r i + x i)| ≤ ε * |r i + x i|) :
    |r n - s n| ≤ n * (ε * B) * Real.exp (n * ε) := by
  apply propagate (e := fun i => |r i - s i|) (mul_nonneg he hb) he
    (by simp [same]) (fun _ => abs_nonneg _)
  intro i hi
  have b : |r i + x i| ≤ |r i - s i| + B := by
    calc
      _ = |r i - s i + s (i+1)| := by rw [exactSum i hi]; ring_nf
      _ ≤ _ := (abs_add_le _ _).trans (add_le_add_right (partialBound i hi) _)
  have a := (rounding i hi).trans (mul_le_mul_of_nonneg_left b he)
  rw [exactSum i hi]
  refine (abs_sub_le _ (r i + x i) _).trans ?_
  rw [add_sub_add_right_eq_sub]
  linarith

/-- Take an integer with p+1 significant bits, round ties to even after
    dropping one low bit. The branch below 2^p is exact. -/
def addNear (p : ℕ) (x y : ℤ) : ℤ :=
  let s := x + y
  if s.natAbs ≤ 2^p then s else 2 * ((s + 1 - (s / 2 + 1) % 2) / 2)

theorem roundingOrder :
    addNear 53 (addNear 53 (2^53) 1) (-(2^53)) = 0 ∧
    addNear 53 (2^53) (addNear 53 1 (-(2^53))) = 1 := by decide

end NyeStack.Propagation
```
