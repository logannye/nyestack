# IntakeDynamics

```lean
import Contraction
import Mathlib.Topology.MetricSpace.Contracting
import Mathlib.Topology.UniformSpace.Pi
import Mathlib.Topology.UniformSpace.Real
import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Finset.Lattice.Fold
import Mathlib.Data.Fintype.BigOperators
import Mathlib.Tactic.NormNum

open Filter Function
open scoped NNReal Topology

noncomputable section

namespace NyeStack.Intake

/-- An existing fixed point suffices. The error budget is in the original metric. -/
theorem residualBound {X : Type*} [MetricSpace X] {f : X → X} {k : ℝ≥0}
    (hf : ContractingWith k f) {z v : X} (hz : IsFixedPt f z)
    {ε : ℝ} (hr : dist v (f v) ≤ ε) :
    dist v z ≤ ε / (1 - (k : ℝ)) :=
  (hf.dist_le_of_fixedPoint v hz).trans
    ((div_le_div_iff_of_pos_right hf.one_sub_K_pos).2 hr)

/-- A computed update can differ from the mathematical update. -/
theorem inexactResidualBound {X : Type*} [MetricSpace X] {f : X → X} {k : ℝ≥0}
    (hf : ContractingWith k f) {z v w : X} (hz : IsFixedPt f z)
    {r δ : ℝ} (hr : dist v w ≤ r) (hδ : dist w (f v) ≤ δ) :
    dist v z ≤ (r + δ) / (1 - (k : ℝ)) :=
  residualBound hf hz ((dist_triangle v w (f v)).trans (add_le_add hr hδ))

/-- Transfer the estimate to a solution in the original problem's vocabulary.
The metric contraction is an additional hypothesis, independent of the ball levels. -/
theorem ballSolutionBound {X : Type} [MetricSpace X] (p : NyeStack.Contraction.Problem X)
    {k : ℝ≥0} (hk : ContractingWith k p.step) :
    ∃ z, p.ball.has z ∧ p.solves z ∧
      NyeStack.Contraction.Limit p.ball.near (NyeStack.Contraction.iter p) z ∧
      (∀ y, p.ball.has y → p.solves y → y = z) ∧
      ∀ v ε, dist v (p.step v) ≤ ε → dist v z ≤ ε / (1 - (k : ℝ)) := by
  obtain ⟨z, hz, hs, hl, hu⟩ := NyeStack.Contraction.localSolution p
  exact ⟨z, hz, hs, hl, hu, fun _ _ hr => residualBound hk ((p.original z hz).2 hs) hr⟩

/-- The convergence, uniqueness and error guarantees name one and the same limit. -/
structure CertifiedLimit {X : Type*} [MetricSpace X] (f : X → X) (k : ℝ≥0) (z : X) : Prop where
  fixed : IsFixedPt f z
  unique : ∀ y, IsFixedPt f y → y = z
  converges : ∀ x, Tendsto (fun n : ℕ => f^[n] x) atTop (𝓝 z)
  bound : ∀ v ε, dist v (f v) ≤ ε → dist v z ≤ ε / (1 - (k : ℝ))

theorem certifyLimit {X : Type*} [MetricSpace X] [CompleteSpace X] [Nonempty X]
    {f : X → X} {k : ℝ≥0} (hf : ContractingWith k f) :
    ∃ z, CertifiedLimit f k z :=
  ⟨ContractingWith.fixedPoint f hf, ⟨hf.fixedPoint_isFixedPt, fun _ hy => hf.fixedPoint_unique hy,
    hf.tendsto_iterate_fixedPoint, fun _ _ hr => residualBound hf hf.fixedPoint_isFixedPt hr⟩⟩

section Rows

variable {S : Type*} [Fintype S]

/-- A signed affine row measured in the sup metric on finite state vectors. -/
theorem affineRowDist (b : ℝ) (w x y : S → ℝ) :
    dist (b + ∑ t, w t * x t) (b + ∑ t, w t * y t) ≤ (∑ t, |w t|) * dist x y := by
  rw [Real.dist_eq, add_sub_add_left_eq_sub, ← Finset.sum_sub_distrib, Finset.sum_mul]
  refine (Finset.abs_sum_le_sum_abs _ _).trans (Finset.sum_le_sum ?_)
  intro t _
  rw [← mul_sub, abs_mul, ← Real.dist_eq]
  exact mul_le_mul_of_nonneg_left (dist_le_pi_dist x y t) (abs_nonneg _)

def linearStep (b : S → ℝ) (M : S → S → ℝ) (x : S → ℝ) (s : S) : ℝ :=
  b s + ∑ t, M s t * x t

/-- Convergence and a posteriori error for the signed linear system (I − M) z = b. -/
theorem solveLinear (b : S → ℝ) (M : S → S → ℝ) {k : ℝ≥0}
    (hk : k < 1) (rows : ∀ s, (∑ t, |M s t|) ≤ (k : ℝ)) :
    ∃ z, CertifiedLimit (linearStep b M) k z := by
  apply certifyLimit
  refine ⟨hk, LipschitzWith.of_dist_le_mul (fun x y => ?_)⟩
  refine (dist_pi_le_iff (mul_nonneg k.val_nonneg dist_nonneg)).2 (fun s => ?_)
  exact (affineRowDist (b s) (M s) x y).trans (mul_le_mul_of_nonneg_right (rows s) dist_nonneg)

variable {A : Type*} [Fintype A] [Nonempty A]

theorem maxSubLe (f g : A → ℝ) {r : ℝ} (h : ∀ a, f a - g a ≤ r) :
    Finset.univ.sup' Finset.univ_nonempty f - Finset.univ.sup' Finset.univ_nonempty g ≤ r := by
  apply sub_le_iff_le_add.2
  exact Finset.sup'_le _ _ fun a ha =>
    (sub_le_iff_le_add.1 (h a)).trans (add_le_add le_rfl (Finset.le_sup' g ha))

theorem maxDistLe (f g : A → ℝ) {r : ℝ} (h : ∀ a, dist (f a) (g a) ≤ r) :
    dist (Finset.univ.sup' Finset.univ_nonempty f)
      (Finset.univ.sup' Finset.univ_nonempty g) ≤ r := by
  simp only [Real.dist_eq, abs_sub_le_iff] at h ⊢
  exact ⟨maxSubLe f g (fun a => (h a).1), maxSubLe g f (fun a => (h a).2)⟩

/-- Finite actions and real one-step rewards. The state space uses the sup metric. -/
def bellman (r : S → A → ℝ) (p : S → A → S → ℝ) (γ : ℝ≥0) (x : S → ℝ) (s : S) : ℝ :=
  Finset.univ.sup' Finset.univ_nonempty fun a => r s a + (γ : ℝ) * ∑ t, p s a t * x t

theorem bellmanContracting (r : S → A → ℝ) (p : S → A → S → ℝ)
    (hp : ∀ s a t, 0 ≤ p s a t) (mass : ∀ s a, ∑ t, p s a t = 1)
    {γ : ℝ≥0} (hγ : γ < 1) : ContractingWith γ (bellman r p γ) := by
  refine ⟨hγ, LipschitzWith.of_dist_le_mul (fun x y => ?_)⟩
  refine (dist_pi_le_iff (mul_nonneg γ.val_nonneg dist_nonneg)).2 (fun s => ?_)
  unfold bellman
  refine maxDistLe _ _ fun a => ?_
  have hrow : ∑ t, |p s a t| = 1 :=
    (Finset.sum_congr rfl (fun t _ => abs_of_nonneg (hp s a t))).trans (mass s a)
  have h := affineRowDist 0 (p s a) x y
  simp only [hrow, one_mul, zero_add, Real.dist_eq] at h
  rw [Real.dist_eq, add_sub_add_left_eq_sub, ← mul_sub, abs_mul, abs_of_nonneg γ.val_nonneg]
  exact mul_le_mul_of_nonneg_left h γ.val_nonneg

/-- Discounted value iteration converges from every initial vector. -/
theorem solveBellman (r : S → A → ℝ) (p : S → A → S → ℝ)
    (hp : ∀ s a t, 0 ≤ p s a t) (mass : ∀ s a, ∑ t, p s a t = 1)
    {γ : ℝ≥0} (hγ : γ < 1) : ∃ z, CertifiedLimit (bellman r p γ) γ z :=
  certifyLimit (bellmanContracting r p hp mass hγ)

/-- A uniform candidate can be certified using just the reward bounds and row masses. -/
theorem constantResidual (r : S → A → ℝ) (p : S → A → S → ℝ)
    (mass : ∀ s a, ∑ t, p s a t = 1) (γ : ℝ≥0) (c : ℝ)
    {ε : ℝ} (hε : 0 ≤ ε) (h : ∀ s a, dist c (r s a + (γ : ℝ) * c) ≤ ε) :
    dist (fun _ : S => c) (bellman r p γ (fun _ => c)) ≤ ε := by
  refine (dist_pi_le_iff hε).2 (fun s => ?_)
  have hs := maxDistLe (fun _ : A => c) (fun a => r s a + (γ : ℝ) * c) (h s)
  simpa only [bellman, ← Finset.sum_mul, mass, one_mul, Finset.sup'_const] using hs

/-- At discount one, every constant vector is fixed for zero reward. -/
theorem unitDiscountNotUnique [Nonempty S] (p : S → A → S → ℝ)
    (mass : ∀ s a, ∑ t, p s a t = 1) :
    ¬ ∃! z, IsFixedPt (bellman (fun _ _ => 0) p 1) z := by
  have allFixed (c : ℝ) : IsFixedPt (bellman (fun _ _ => 0) p 1) (fun _ => c) := by
    change bellman (fun _ _ => 0) p 1 (fun _ => c) = _
    funext s
    simp only [bellman, ← Finset.sum_mul, mass, NNReal.coe_one, one_mul, zero_add, Finset.sup'_const]
  rintro ⟨z, _, unique⟩
  have heq := (unique _ (allFixed 0)).trans (unique _ (allFixed 1)).symm
  exact zero_ne_one (congrFun heq (Classical.choice (inferInstance : Nonempty S)))

end Rows

/-- Signed weights of total mass one can expand distances even at discount one half. -/
theorem signedMassInsufficient :
    ∃ p : Bool → ℝ, (∑ t, p t = 1) ∧
      ¬ LipschitzWith 1 (fun x : Bool → ℝ => (1 / 2 : ℝ) * ∑ t, p t * x t) := by
  let p (t : Bool) : ℝ := if t then 2 else -1
  let x (t : Bool) : ℝ := if t then 1 else -1
  let y (_ : Bool) : ℝ := 0
  refine ⟨p, by norm_num [p, Fintype.sum_bool], ?_⟩
  intro h
  have hxy : dist x y ≤ 1 := by
    apply (dist_pi_le_iff zero_le_one).2
    intro t
    cases t <;> norm_num [x, y, Real.dist_eq]
  have hs := h.dist_le_mul x y
  rw [NNReal.coe_one, one_mul] at hs
  have bad := hs.trans hxy
  norm_num [p, x, y, Fintype.sum_bool, Real.dist_eq] at bad

end NyeStack.Intake
```
