# Quantifiers and exact derivatives

The union bound requires no independence. The moving singleton uses counting measure. For ODE uniqueness both trajectories solve the same equation on a common interval with one Lipschitz constant in state. The expression language admits integer constants and exact polynomial operations.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Analysis.ODE.ExistUnique
import Mathlib.Analysis.Convex.Extrema
import Mathlib.Analysis.Calculus.Deriv.Polynomial
import Mathlib.MeasureTheory.Measure.Real
import Mathlib.MeasureTheory.Measure.Count
import Mathlib.MeasureTheory.Integral.DominatedConvergence
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

namespace NyeStack.Bounds
open MeasureTheory Set Filter
open scoped NNReal Topology
noncomputable section

theorem union {Ω ι : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] (s : Finset ι) (E : ι → Set Ω) :
    μ.real (⋃ i ∈ s, E i) ≤ ∑ i ∈ s, μ.real (E i) :=
  measureReal_biUnion_finset_le s E

def spike (n : ℕ) : ℕ → ℝ := ({n} : Set ℕ).indicator (fun _ => 1)

theorem escape : (∀ k, Tendsto (fun n => spike n k) atTop (𝓝 0)) ∧
    (∀ n, (∫ k, spike n k ∂Measure.count) = 1) := by
  constructor
  · intro k
    exact tendsto_const_nhds.congr' ((eventually_gt_atTop k).mono fun n hn =>
      (indicator_of_notMem (show k ∉ ({n} : Set ℕ) from hn.ne) _).symm)
  · intro n
    rw [spike, integral_indicator (measurableSet_singleton _), integral_singleton]
    simp [measureReal_def]

theorem unique {V : Type*} [NormedAddCommGroup V] [NormedSpace ℝ V]
    {K : ℝ≥0} {F : ℝ → V → V} {x y : ℝ → V} {s : ℝ}
    (lip : ∀ t, LipschitzWith K (F t))
    (dx : ∀ t, HasDerivAt x (F t (x t)) t) (dy : ∀ t, HasDerivAt y (F t (y t)) t)
    (initial : x s = y s) : x = y :=
  ODE_solution_unique_univ (s := fun _ => Set.univ) (v := F)
    (fun t => (lip t).lipschitzOnWith) (fun t => ⟨dx t, mem_univ _⟩)
    (fun t => ⟨dy t, mem_univ _⟩) initial

/-- The solutions need only share the given interval. Within-derivatives allow
    one-sided endpoints, and the common initial time may lie anywhere inside. -/
theorem uniqueInterval {V : Type*} [NormedAddCommGroup V] [NormedSpace ℝ V]
    {K : ℝ≥0} {F : ℝ → V → V} {x y : ℝ → V} {s : ℝ} {I : Set ℝ}
    (interval : OrdConnected I) (start : s ∈ I)
    (lip : ∀ t ∈ I, LipschitzWith K (F t))
    (dx : ∀ t ∈ I, HasDerivWithinAt x (F t (x t)) I t)
    (dy : ∀ t ∈ I, HasDerivWithinAt y (F t (y t)) I t)
    (initial : x s = y s) : EqOn x y I := by
  have cx : ContinuousOn x I := fun t ht => (dx t ht).continuousWithinAt
  have cy : ContinuousOn y I := fun t ht => (dy t ht).continuousWithinAt
  intro t ht
  rcases le_total s t with order | order
  · have inside := interval.out start ht
    have included (u : ℝ) (hu : u ∈ Ico s t) := inside (Ico_subset_Icc_self hu)
    have right (u : ℝ) (hu : u ∈ Ico s t) : I ∈ 𝓝[≥] u :=
      mem_of_superset (Icc_mem_nhdsGE_of_mem hu) inside
    exact ODE_solution_unique_of_mem_Icc_right (s := fun _ => univ) (v := F)
      (fun u hu => (lip u (included u hu)).lipschitzOnWith)
      (cx.mono inside) (fun u hu => (dx u (included u hu)).mono_of_mem_nhdsWithin (right u hu))
      (fun _ _ => mem_univ _) (cy.mono inside)
      (fun u hu => (dy u (included u hu)).mono_of_mem_nhdsWithin (right u hu))
      (fun _ _ => mem_univ _) initial (right_mem_Icc.mpr order)
  · have inside := interval.out ht start
    have included (u : ℝ) (hu : u ∈ Ioc t s) := inside (Ioc_subset_Icc_self hu)
    have left (u : ℝ) (hu : u ∈ Ioc t s) : I ∈ 𝓝[≤] u :=
      mem_of_superset (Icc_mem_nhdsLE_of_mem hu) inside
    exact ODE_solution_unique_of_mem_Icc_left (s := fun _ => univ) (v := F)
      (fun u hu => (lip u (included u hu)).lipschitzOnWith)
      (cx.mono inside) (fun u hu => (dx u (included u hu)).mono_of_mem_nhdsWithin (left u hu))
      (fun _ _ => mem_univ _) (cy.mono inside)
      (fun u hu => (dy u (included u hu)).mono_of_mem_nhdsWithin (left u hu))
      (fun _ _ => mem_univ _) initial (left_mem_Icc.mpr order)

/-- Interior data determine both sides, even when the solution is specified
    only on the closed unit interval. -/
theorem unitSpeed {x : ℝ → ℝ} (h : x (1/2) = 1/2)
    (dx : ∀ t ∈ Icc (0 : ℝ) 1, HasDerivWithinAt x 1 (Icc 0 1) t) :
    EqOn x id (Icc 0 1) :=
  uniqueInterval (s := 1/2) (F := fun _ _ => 1) ordConnected_Icc
    (by constructor <;> norm_num) (fun _ _ => LipschitzWith.const 1) dx
    (fun t _ => (hasDerivAt_id t).hasDerivWithinAt) h

/-- With a square-root field, identical initial data admit different solutions. -/
theorem loseLipschitz :
    let F := fun x : ℝ => 2 * Real.sqrt x
    let I := Icc (0 : ℝ) 1
    (∀ t ∈ I, HasDerivWithinAt (fun _ => 0) (F 0) I t) ∧
    (∀ t ∈ I, HasDerivWithinAt (fun u => u^2) (F (t^2)) I t) ∧
    (0 : ℝ)^2 = 0 ∧ ¬ EqOn (fun u => u^2) (fun _ => 0) I ∧
    ¬ ∃ K, LipschitzWith K F := by
  intro F I
  have flat (t : ℝ) (_ : t ∈ I) : HasDerivWithinAt (fun _ => 0) (F 0) I t := by
    simpa [F] using (hasDerivAt_const t (0 : ℝ)).hasDerivWithinAt (s := I)
  have climb (t : ℝ) (ht : t ∈ I) : HasDerivWithinAt (fun u => u^2) (F (t^2)) I t := by
    apply HasDerivAt.hasDerivWithinAt
    convert ((hasDerivAt_id' t).pow 2) using 1
    simp [F, Real.sqrt_sq ht.1]
  have different : ¬ EqOn (fun u => u^2) (fun _ => 0) I := by
    intro same
    have atOne := same (show (1 : ℝ) ∈ I from ⟨zero_le_one, le_rfl⟩)
    norm_num at atOne
  refine ⟨flat, climb, by norm_num, different, ?_⟩
  rintro ⟨K, lip⟩
  exact different (uniqueInterval (s := 0) (F := fun _ => F) ordConnected_Icc
    ⟨le_rfl, zero_le_one⟩ (fun _ _ => lip) climb flat (by norm_num))

/-- Removing the time zero disconnects the domain. The zero field is
    Lipschitz, yet data at −1 no longer determine the value at 1. -/
theorem disconnectedTime :
    let y := fun t : ℝ => if t < 0 then (0 : ℝ) else 1
    (∀ t : ℝ, t ≠ 0 → HasDerivAt y 0 t) ∧ y (-1) = 0 ∧ y 1 ≠ 0 := by
  intro y
  refine ⟨?_, by norm_num [y], by norm_num [y]⟩
  intro t ht
  rcases lt_or_gt_of_ne ht with h | h
  · apply (hasDerivAt_const t (0 : ℝ)).congr_of_eventuallyEq
    exact (eventually_lt_nhds h).mono fun _ hx => ite_eq_left hx
  · apply (hasDerivAt_const t (1 : ℝ)).congr_of_eventuallyEq
    exact (eventually_gt_nhds h).mono fun _ hx => ite_eq_right hx.not_gt

theorem convex {V : Type*} [NormedAddCommGroup V] [NormedSpace ℝ V]
    {C : Set V} {x : V} {f : V → ℝ} (hx : x ∈ C) (hc : ConvexOn ℝ C f)
    (hl : IsLocalMinOn f C x) : IsMinOn f C x :=
  IsMinOn.of_isLocalMinOn_of_convexOn hx hl hc

theorem stationary : HasDerivAt (fun t : ℝ => -(t^2)) 0 0 ∧
    ¬ IsMinOn (fun t : ℝ => -(t^2)) univ 0 := by
  constructor
  · convert ((hasDerivAt_id' (0 : ℝ)).pow 2).neg using 1
    norm_num
  · intro h
    have hh := h (mem_univ (1 : ℝ))
    norm_num at hh

end

/-- The syntax tree supports executable integer coefficients. Evaluation can be exact. -/
inductive Expr where
  | var
  | lit : ℤ → Expr
  | add : Expr → Expr → Expr
  | mul : Expr → Expr → Expr

def Expr.eval {R : Type*} [Ring R] (x : R) : Expr → R
  | .var => x
  | .lit c => c
  | .add a b => eval x a + eval x b
  | .mul a b => eval x a * eval x b

def Expr.diff : Expr → Expr
  | .var => .lit 1
  | .lit _ => .lit 0
  | .add a b => .add a.diff b.diff
  | .mul a b => .add (.mul a.diff b) (.mul a b.diff)

theorem differentiate (p : Expr) (x : ℝ) :
    HasDerivAt (fun t => p.eval t) (p.diff.eval x) x := by
  induction p with
  | var => simpa [Expr.eval, Expr.diff] using hasDerivAt_id' x
  | lit c => simpa [Expr.eval, Expr.diff] using hasDerivAt_const x (c : ℝ)
  | add a b ha hb => exact ha.add hb
  | mul a b ha hb => exact ha.mul hb

theorem arbitrary (p : Polynomial ℝ) (x : ℝ) :
    HasDerivAt (fun y => p.eval y) (p.derivative.eval x) x := p.hasDerivAt x

theorem square (x : ℝ) : HasDerivAt (fun t => t*t) (2*x) x := by
  convert differentiate (.mul .var .var) x using 1 <;>
    simp [Expr.diff, Expr.eval, two_mul]

example : (Expr.mul .var .var).diff.eval (3 : ℤ) = 6 := by decide
end NyeStack.Bounds
```
