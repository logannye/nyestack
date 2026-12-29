# IntakeTrajectory

```lean
import IntakeInterval
import Mathlib.Analysis.ODE.Gronwall
import Mathlib.Tactic.Ring

/-! Transfer a certified forcing enclosure to continuous trajectories. -/

open Set
open scoped NNReal

namespace NyeStack.Intake

/-- A continuous residual for a surrogate field and an error in that field contribute
additively. The spatial Lipschitz hypothesis only applies on the specified regions. -/
theorem trajectoryError {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    {v w : ℝ → E → E} {region : ℝ → Set E} {K : ℝ≥0}
    {f f' g : ℝ → E} {a b δ ρ η : ℝ}
    (hv : ∀ t ∈ Ico a b, LipschitzOnWith K (v t) (region t))
    (hf : ContinuousOn f (Icc a b))
    (hf' : ∀ t ∈ Ico a b, HasDerivWithinAt f (f' t) (Ici t) t)
    (hr : ∀ t ∈ Ico a b, dist (f' t) (w t (f t)) ≤ ρ)
    (hw : ∀ t ∈ Ico a b, dist (w t (f t)) (v t (f t)) ≤ η)
    (hfr : ∀ t ∈ Ico a b, f t ∈ region t)
    (hg : ContinuousOn g (Icc a b))
    (hg' : ∀ t ∈ Ico a b, HasDerivWithinAt g (v t (g t)) (Ici t) t)
    (hgr : ∀ t ∈ Ico a b, g t ∈ region t)
    (ha : dist (f a) (g a) ≤ δ) :
    ∀ t ∈ Icc a b, dist (f t) (g t) ≤ gronwallBound δ K (ρ + η) (t - a) := by
  have hres (t : ℝ) (ht : t ∈ Ico a b) : dist (f' t) (v t (f t)) ≤ ρ + η :=
    (dist_triangle _ (w t (f t)) _).trans (add_le_add (hr t ht) (hw t ht))
  simpa only [add_zero] using
    dist_le_of_approx_trajectories_ODE_of_mem (g' := fun t => v t (g t)) (εg := 0)
      hv hf hf' hres hfr hg hg' (fun _ _ => (dist_self _).le) hgr ha

/-- Forcing by the rational midpoint of the log interval costs at most 1/20
per unit time before propagation through the dynamics. -/
theorem logDrivenError {u : ℝ → ℝ → ℝ} {K : ℝ≥0} {f f' g : ℝ → ℝ} {a b δ ρ : ℝ}
    (hu : ∀ t, LipschitzWith K (u t))
    (hf : ContinuousOn f (Icc a b))
    (hf' : ∀ t ∈ Ico a b, HasDerivWithinAt f (f' t) (Ici t) t)
    (hr : ∀ t ∈ Ico a b, dist (f' t) (u t (f t) + 9 / 20) ≤ ρ)
    (hg : ContinuousOn g (Icc a b))
    (hg' : ∀ t ∈ Ico a b, HasDerivWithinAt g (u t (g t) + Real.log (3 / 2)) (Ici t) t)
    (ha : dist (f a) (g a) ≤ δ) :
    ∀ t ∈ Icc a b, dist (f t) (g t) ≤ gronwallBound δ K (ρ + 1 / 20) (t - a) := by
  have hv (t : ℝ) : LipschitzWith K (fun x => u t x + Real.log (3 / 2)) := by
    refine LipschitzWith.of_dist_le_mul fun x y => ?_
    rw [Real.dist_eq, add_sub_add_right_eq_sub, ← Real.dist_eq]
    exact (hu t).dist_le_mul x y
  refine trajectoryError (v := fun t x => u t x + Real.log (3 / 2))
    (w := fun t x => u t x + 9 / 20) (region := fun _ => univ)
    (fun t _ => (hv t).lipschitzOnWith) hf hf' hr ?_ (fun _ _ => trivial)
    hg hg' (fun _ _ => trivial) ha
  intro t _
  obtain ⟨lo, hi⟩ := logRewardEnclosure
  rw [Real.dist_eq, add_sub_add_left_eq_sub, abs_sub_le_iff]
  constructor <;> linarith

/-- An exact classical profile for y' = y + c, with arbitrary initial value d. -/
theorem affineTrajectory (d c : ℝ) :
    Continuous (gronwallBound d 1 c) ∧ gronwallBound d 1 c 0 = d ∧
    ∀ t, HasDerivAt (gronwallBound d 1 c) (gronwallBound d 1 c t + c) t := by
  refine ⟨continuous_iff_continuousAt.2 (fun t =>
    (hasDerivAt_gronwallBound d 1 c t).continuousAt), gronwallBound_x0 d 1 c, ?_⟩
  intro t
  simpa only [one_mul] using hasDerivAt_gronwallBound d 1 c t

/-- A fully specified application on every nonnegative time horizon. -/
theorem logTrajectory (t : ℝ) (ht : 0 ≤ t) :
    dist (gronwallBound 0 1 (9 / 20) t) (gronwallBound 0 1 (Real.log (3 / 2)) t) ≤
      (Real.exp t - 1) / 20 := by
  obtain ⟨hf, hf0, hf'⟩ := affineTrajectory 0 (9 / 20)
  obtain ⟨hg, hg0, hg'⟩ := affineTrajectory 0 (Real.log (3 / 2))
  have h := logDrivenError (a := 0) (b := t) (δ := 0) (ρ := 0)
    (u := fun _ x => x) (K := 1) (f := gronwallBound 0 1 (9 / 20))
    (g := gronwallBound 0 1 (Real.log (3 / 2)))
    (f' := fun s => gronwallBound 0 1 (9 / 20) s + 9 / 20)
    (fun _ => LipschitzWith.id) hf.continuousOn (fun s _ => (hf' s).hasDerivWithinAt)
    (fun _ _ => (dist_self _).le) hg.continuousOn (fun s _ => (hg' s).hasDerivWithinAt)
    (by simp [hf0, hg0]) t ⟨ht, le_rfl⟩
  calc
    _ ≤ gronwallBound 0 1 (1 / 20) t := by
      simpa only [NNReal.coe_one, zero_add, sub_zero] using h
    _ = (Real.exp t - 1) / 20 := by
      simp only [gronwallBound_of_K_ne_0 one_ne_zero, one_mul]
      ring

/-- Even exact solutions of the same equation can differ at the initial time. -/
theorem omittedInitialError :
    ∃ f g : ℝ → ℝ, (∀ t, HasDerivAt f (f t + Real.log (3 / 2)) t) ∧
      (∀ t, HasDerivAt g (g t + Real.log (3 / 2)) t) ∧
      ¬ (∀ t, 0 ≤ t → dist (f t) (g t) ≤ gronwallBound 0 1 0 t) := by
  refine ⟨_, _, (affineTrajectory 1 (Real.log (3 / 2))).2.2,
    (affineTrajectory 0 (Real.log (3 / 2))).2.2, ?_⟩
  intro h
  have bad := h 0 le_rfl
  norm_num [gronwallBound_x0, Real.dist_eq] at bad

end NyeStack.Intake
```
