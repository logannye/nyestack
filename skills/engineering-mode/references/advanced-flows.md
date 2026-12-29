# Evolution and observation

Forward differentiable solutions in a fixed time unit. Coupling is angular frequency per clock. Neuron reset is instantaneous with no refractory delay. No inference about measured populations or devices follows.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Analysis.SpecialFunctions.ExpDeriv
import Mathlib.Analysis.SpecialFunctions.Log.Basic
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Inverse
import Mathlib.Analysis.Calculus.Deriv.MeanValue
import Mathlib.Analysis.Calculus.Deriv.Inv
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

namespace NyeStack.Flows
open Filter Real Set
open scoped Topology
noncomputable section

theorem conserved {f : ℝ → ℝ} (d : ∀ t, 0 ≤ t → HasDerivAt f 0 t)
    {t : ℝ} (ht : 0 ≤ t) : f t = f 0 := by
  rcases ht.eq_or_lt with e | p
  · rw [e]
  obtain ⟨_, _, h⟩ := exists_hasDerivAt_eq_slope f (fun _ => 0) p
    (fun u hu => (d u hu.1).continuousAt.continuousWithinAt)
    (fun u hu => d u hu.1.le)
  rw [eq_div_iff (sub_ne_zero.mpr p.ne'), zero_mul] at h
  exact sub_eq_zero.mp h.symm

/-- For any two Cartesian components, angular momentum relative to the
    center is conserved. The three pairs give the vector in three dimensions. -/
theorem angular {I : Type*} (m : ℝ) (x v : I → ℝ → ℝ) (c : ℝ → ℝ)
    (dx : ∀ i t, 0 ≤ t → HasDerivAt (x i) (v i t) t)
    (dv : ∀ i t, 0 ≤ t → HasDerivAt (v i) (c t * x i t) t)
    (i j : I) {t : ℝ} (ht : 0 ≤ t) :
    m * (x i t * v j t - x j t * v i t) = m * (x i 0 * v j 0 - x j 0 * v i 0) := by
  apply conserved (f := fun s => m * (x i s * v j s - x j s * v i s)) _ ht
  intro s hs
  convert (((dx i s hs).mul (dv j s hs)).sub ((dx j s hs).mul (dv i s hs))).const_mul m
    using 1
  ring

/-- Integrating factor. Only forward evolution is needed. -/
theorem decay {z : ℝ → ℝ} {r : ℝ}
    (dz : ∀ t, 0 ≤ t → HasDerivAt z (-r * z t) t)
    {t : ℝ} (ht : 0 ≤ t) : z t = z 0 * exp (-(r*t)) := by
  have d (s : ℝ) (hs : 0 ≤ s) :
      HasDerivAt (fun u => z u * exp (r*u)) 0 s := by
    convert (dz s hs).mul (((hasDerivAt_id' s).const_mul r).exp) using 1
    ring
  have h := conserved d ht
  simp only [mul_zero, exp_zero, mul_one] at h
  rw [exp_neg, ← div_eq_mul_inv, eq_div_iff (exp_pos _).ne']
  exact h

theorem decayLimit {z : ℝ → ℝ} {r : ℝ} (hr : 0 < r)
    (dz : ∀ t, 0 ≤ t → HasDerivAt z (-r * z t) t) :
    Tendsto z atTop (𝓝 0) := by
  have h : Tendsto (fun t : ℝ => exp (-(r*t))) atTop (𝓝 0) :=
    tendsto_exp_atBot.comp (tendsto_neg_atBot_iff.mpr ((tendsto_const_mul_atTop_of_pos hr).mpr tendsto_id))
  have H := h.const_mul (z 0)
  rw [mul_zero] at H
  exact H.congr' ((eventually_ge_atTop (0 : ℝ)).mono fun _ ht => (decay dz ht).symm)

/-- Positive population. r is per unit time and K has the same unit as x. -/
theorem logistic {x : ℝ → ℝ} {r K : ℝ} (hr : 0 < r) (hk : 0 < K)
    (pos : ∀ t, 0 ≤ t → 0 < x t)
    (ode : ∀ t, 0 ≤ t → HasDerivAt x (r * x t * (1 - x t / K)) t) :
    Tendsto x atTop (𝓝 K) := by
  let z := fun u => K / x u - 1
  have dz (u : ℝ) (hu : 0 ≤ u) : HasDerivAt z (-r * z u) u := by
    have nz := (pos u hu).ne'
    convert ((hasDerivAt_const u K).div (ode u hu) nz).sub_const 1 using 1
    dsimp [z]
    field_simp
    ring
  have h := (decayLimit hr dz).add_const 1
  rw [zero_add] at h
  have H := (tendsto_const_nhds (x := K)).div h one_ne_zero
  rw [div_one] at H
  exact H.congr' ((eventually_ge_atTop (0 : ℝ)).mono fun t _ => by
    simp [z, hk.ne'])

theorem zeroSolution (r K : ℝ) :
    (∀ t : ℝ, HasDerivAt (fun _ => (0:ℝ)) (r * 0 * (1 - 0 / K)) t) := by
  intro t
  simpa using hasDerivAt_const t (0:ℝ)

/-- Coupling k is per clock, difference θ = first phase minus second.
    Existence of a constant phase gap is distinct from stability. -/
theorem locking {d k : ℝ} (hk : 0 ≤ k) :
    (∃ θ, d - 2*k*sin θ = 0) ↔ |d| ≤ 2*k := by
  constructor
  · rintro ⟨u,h⟩
    rw [sub_eq_zero.mp h, abs_mul, abs_of_nonneg (by linarith : 0 ≤ 2*k)]
    exact mul_le_of_le_one_right (by linarith) (abs_sin_le_one u)
  · intro h
    rcases hk.eq_or_lt with e | p
    · subst k
      obtain rfl : d = 0 := abs_nonpos_iff.mp (by simpa using h)
      exact ⟨0,by simp⟩
    have q : 0 < 2*k := by linarith
    have h' := abs_le.mp h
    refine ⟨arcsin (d / (2*k)), ?_⟩
    rw [sin_arcsin ((le_div_iff₀ q).mpr (by linarith)) ((div_le_iff₀ q).mpr (by linarith)),
        mul_div_cancel₀ _ q.ne', sub_self]

theorem paired {ω₁ ω₂ k : ℝ} (hk : 0 ≤ k) :
    (∃ θ, ω₁ + k*sin (-θ) = ω₂ + k*sin θ) ↔ |ω₁ - ω₂| ≤ 2*k := by
  rw [← locking hk]
  exact exists_congr fun θ => by rw [sin_neg]; constructor <;> intro h <;> linarith

/-- A convention with the total coupling divided between two clocks. -/
theorem split {d K : ℝ} (hK : 0 ≤ K) :
    (∃ θ, d - 2*(K/2)*sin θ = 0) ↔ |d| ≤ K := by
  rw [locking (by linarith : (0:ℝ) ≤ K/2), show 2*(K/2) = K by ring]

/-- The voltage limit U is resting potential plus resistance times current.
    r is the reciprocal time constant. The reset voltage is x 0. -/
theorem voltage {x : ℝ → ℝ} {r U t : ℝ}
    (ode : ∀ s, 0 ≤ s → HasDerivAt x (r * (U - x s)) s)
    (ht : 0 ≤ t) : U - x t = (U - x 0) * exp (-(r*t)) := by
  apply decay (z := fun s => U - x s) (r := r) _ ht
  intro s hs
  convert (ode s hs).const_sub U using 1
  ring

def period (U reset θ r : ℝ) := log ((U-reset)/(U-θ)) / r

theorem crossing {x : ℝ → ℝ} {r U θ : ℝ}
    (hr : 0 < r) (reset : x 0 < θ)
    (ode : ∀ s, 0 ≤ s → HasDerivAt x (r * (U - x s)) s) :
    (∃ t, 0 ≤ t ∧ x t = θ) ↔ θ < U := by
  constructor
  · rintro ⟨t,ht,hit⟩
    have v := voltage ode ht
    rw [hit, exp_neg, ← div_eq_mul_inv, eq_div_iff (exp_pos _).ne'] at v
    have e : 1 ≤ exp (r*t) := one_le_exp_iff.mpr (mul_nonneg hr.le ht)
    by_contra! h
    have bad := mul_nonpos_of_nonpos_of_nonneg (sub_nonpos.mpr h) (sub_nonneg.mpr e)
    nlinarith
  · intro above
    have q : 1 < (U - x 0)/(U - θ) :=
      (one_lt_div (sub_pos.mpr above)).mpr (by linarith)
    have ht := div_pos (log_pos q) hr
    refine ⟨_,ht.le,?_⟩
    have v := voltage ode ht.le
    rw [mul_div_cancel₀ _ hr.ne', exp_neg, exp_log (zero_lt_one.trans q)] at v
    have a : U - x 0 ≠ 0 := (sub_pos.mpr (reset.trans above)).ne'
    rw [inv_div, mul_div_cancel₀ _ a] at v
    linarith

/-- With instantaneous identical resets and no refractory delay, every
    crossing occurs one period after the previous reset. -/
theorem interval {x : ℝ → ℝ} {r U θ t : ℝ}
    (hr : 0 < r) (above : θ < U) (ht : 0 ≤ t) (hit : x t = θ)
    (ode : ∀ s, 0 ≤ s → HasDerivAt x (r * (U - x s)) s) :
    t = period U (x 0) θ r := by
  have v := voltage ode ht
  rw [hit, exp_neg, ← div_eq_mul_inv, eq_div_iff (exp_pos _).ne'] at v
  rw [period, ← v, mul_div_cancel_left₀ _ (sub_pos.mpr above).ne', log_exp,
    mul_div_cancel_left₀ _ hr.ne']

theorem frequency {spike : ℕ → ℝ} {x : ℕ → ℝ → ℝ} {r U θ reset : ℝ}
    (hr : 0 < r) (above : θ < U)
    (ode : ∀ n s, 0 ≤ s → HasDerivAt (x n) (r * (U - x n s)) s)
    (start : ∀ n, x n 0 = reset) (origin : spike 0 = 0)
    (positive : ∀ n, spike n < spike (n+1))
    (hit : ∀ n, x n (spike (n+1) - spike n) = θ) (n : ℕ) (hn : n ≠ 0) :
    (n:ℝ) / spike n = r / log ((U-reset)/(U-θ)) := by
  have times (i : ℕ) : spike i = (i:ℝ) * period U reset θ r := by
    induction i with
    | zero => simp [origin]
    | succ i ih =>
      have d := interval hr above (sub_pos.mpr (positive i)).le (hit i) (ode i)
      rw [start] at d
      rw [Nat.cast_succ, add_mul, one_mul]
      linarith
  rw [times, div_mul_cancel_left₀ (Nat.cast_ne_zero.mpr hn) _, period, inv_div]

theorem asymptote {x : ℝ → ℝ} {r U : ℝ} (hr : 0 < r) (reset : x 0 < U)
    (ode : ∀ s, 0 ≤ s → HasDerivAt x (r * (U - x s)) s) :
    Tendsto x atTop (𝓝 U) ∧ ¬ ∃ t, 0 ≤ t ∧ x t = U := by
  refine ⟨?_,fun h => lt_irrefl U ((crossing hr reset ode).mp h)⟩
  have dz (s : ℝ) (hs : 0 ≤ s) :
      HasDerivAt (fun a => U - x a) (-r * (U-x s)) s := by
    rw [neg_mul]
    exact (ode s hs).const_sub U
  have h := (decayLimit (z := fun s => U - x s) hr dz).const_sub U
  simpa using h

end
end NyeStack.Flows
```
