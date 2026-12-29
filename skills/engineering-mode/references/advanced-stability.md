# Lyapunov stability

Discrete updates and continuous flows use different strict matrix inequalities. The real matrix criteria use fixed coefficients and finite coordinates with the sup norm. The general discrete criterion allows any continuous positive definite degree-two homogeneous form on a finite-dimensional real normed space.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Analysis.ODE.ExistUnique
import Mathlib.Analysis.SpecialFunctions.Exponential
import Mathlib.Analysis.SpecialFunctions.ExpDeriv
import Mathlib.LinearAlgebra.Matrix.PosDef
import Mathlib.Analysis.Normed.Module.FiniteDimension
import Mathlib.Analysis.Normed.Module.RCLike.Real
import Mathlib.Analysis.SpecialFunctions.Pow.Real
import Mathlib.Topology.Algebra.InfiniteSum.Real
import Mathlib.Analysis.Convex.Extrema
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Ring

namespace NyeStack.Stability
open Metric Filter Finset
open scoped Topology
variable {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E] [FiniteDimensional ℝ E]

/-- A continuous positive definite form homogeneous of degree two is
    uniformly coercive in finite dimensions. -/
theorem lower {V : E → ℝ} (ct : Continuous V)
    (hom : ∀ (r : ℝ) x, V (r • x) = r^2 * V x)
    (pos : ∀ x, x ≠ 0 → 0 < V x) :
    ∃ c > 0, ∀ x, c * ‖x‖^2 ≤ V x := by
  have zero : V 0 = 0 := by simpa using hom 0 0
  rcases subsingleton_or_nontrivial E with h | h
  · exact ⟨1,one_pos,fun x => by simp [Subsingleton.elim x (0:E), zero]⟩
  obtain ⟨a,ha,least⟩ := (isCompact_sphere (0:E) 1).exists_isMinOn
    (NormedSpace.sphere_nonempty.mpr zero_le_one) ct.continuousOn
  refine ⟨V a,pos a (by intro h0; simp [h0] at ha),?_⟩
  intro x
  by_cases e : x = 0
  · simp [e, zero]
  have hnorm := norm_pos_iff.mpr e
  have unit : ‖x‖⁻¹ • x ∈ sphere (0:E) 1 := by
    rw [mem_sphere_zero_iff_norm, norm_smul, Real.norm_of_nonneg (by positivity),
      inv_mul_cancel₀ hnorm.ne']
  have b : V a ≤ V (‖x‖⁻¹ • x) := least unit
  rw [hom, inv_pow, inv_mul_eq_div] at b
  exact (le_div_iff₀ (by positivity)).mp b

/-- The conclusion includes Lyapunov stability and convergence for every
    initial state. No rates or continuous-time system are assumed. -/
theorem strict {V : E → ℝ} (A : E →L[ℝ] E)
    (ct : Continuous V) (hom : ∀ (r : ℝ) x, V (r • x) = r^2 * V x)
    (pos : ∀ x, x ≠ 0 → 0 < V x)
    (strictly : ∀ x, x ≠ 0 → V (A x) < V x) :
    (∀ ε : ℝ, 0 < ε → ∃ δ : ℝ, 0 < δ ∧ ∀ x, ‖x‖ < δ → ∀ n : ℕ, ‖A^[n] x‖ < ε) ∧
    (∀ x, Tendsto (fun n : ℕ => A^[n] x) atTop (𝓝 0)) := by
  have zero : V 0 = 0 := by simpa using hom 0 0
  obtain ⟨c,hc,lo⟩ := lower ct hom pos
  obtain ⟨b,hb,loss⟩ := lower (ct.sub (ct.comp A.continuous))
    (fun r x => by simp only [Pi.sub_apply,Function.comp_apply,map_smul,hom,mul_sub])
    (fun x h => sub_pos.mpr (strictly x h))
  have nn (x : E) := (mul_nonneg hc.le (sq_nonneg ‖x‖)).trans (lo x)
  have drop (x : E) (n : ℕ) :
      b * ‖A^[n] x‖^2 ≤ V (A^[n] x) - V (A^[n+1] x) := by
    rw [Function.iterate_succ_apply']
    exact loss _
  constructor
  · intro ε he
    obtain ⟨δ,hd,small⟩ := Metric.continuousAt_iff.mp (ct.continuousAt (x := 0))
      (c * ε^2) (by positivity)
    refine ⟨δ,hd,fun x hx n => ?_⟩
    have h := small (show dist x 0 < δ from by rwa [dist_zero_right])
    rw [Real.dist_eq,zero,sub_zero,abs_of_nonneg (nn x)] at h
    have le : V (A^[n] x) ≤ V x := by
      induction n with
      | zero => exact le_rfl
      | succ n ih => nlinarith [drop x n, mul_nonneg hb.le (sq_nonneg ‖A^[n] x‖)]
    have sq := lt_of_mul_lt_mul_left ((lo _).trans_lt (le.trans_lt h)) hc.le
    nlinarith
  · intro x
    have sum : Summable (fun n : ℕ => b * ‖A^[n] x‖^2) := by
      refine summable_of_sum_range_le (fun _ => by positivity) (c := V x) (fun n => ?_)
      refine (sum_le_sum (s := range n) (fun i _ => drop x i)).trans ?_
      rw [sum_range_sub', Function.iterate_zero_apply]
      exact sub_le_self _ (nn _)
    have h := (sum.tendsto_atTop_zero.div_const b).sqrt
    rw [zero_div,Real.sqrt_zero] at h
    apply tendsto_zero_iff_norm_tendsto_zero.mpr
    simpa only [mul_div_cancel_left₀ _ hb.ne',Real.sqrt_sq (norm_nonneg _)] using h

theorem equalityIsInsufficient :
    (∀ x : ℝ, (id x)^2 ≤ x^2) ∧ ¬ Tendsto (fun n : ℕ => id^[n] (1:ℝ)) atTop (𝓝 0) := by
  refine ⟨fun _ => le_rfl,fun h => ?_⟩
  simp at h

open Matrix NormedSpace
open scoped ComplexOrder
variable {ι : Type*} [Fintype ι]
noncomputable section

/-- Real state coordinates use the sup norm. -/
def generator (A : Matrix ι ι ℝ) : (ι → ℝ) →L[ℝ] (ι → ℝ) :=
  A.mulVecLin.toContinuousLinearMap

def energy (P : Matrix ι ι ℝ) (x : ι → ℝ) : ℝ := x ⬝ᵥ (P *ᵥ x)

theorem energyContinuous (P : Matrix ι ι ℝ) : Continuous (energy P) :=
  continuous_id.dotProduct (generator P).continuous

theorem energyScale (P : Matrix ι ι ℝ) (r : ℝ) (x : ι → ℝ) :
    energy P (r • x) = r^2 * energy P x := by
  rw [energy, energy, mulVec_smul, smul_dotProduct, dotProduct_smul, smul_eq_mul,
    smul_eq_mul, pow_two, mul_assoc]

theorem energyPositive {P : Matrix ι ι ℝ} (h : P.PosDef) (x : ι → ℝ) (hx : x ≠ 0) :
    0 < energy P x := by
  simpa only [energy, star_trivial] using h.dotProduct_mulVec_pos hx

theorem oneStep (P A : Matrix ι ι ℝ) (x : ι → ℝ) :
    energy (P - Aᵀ * P * A) x = energy P x - energy P (A *ᵥ x) := by
  unfold energy
  rw [sub_mulVec, dotProduct_sub, ← mulVec_mulVec, ← mulVec_mulVec,
    dotProduct_mulVec x Aᵀ, vecMul_transpose]

/-- The discrete Lyapunov matrix inequality implies both stability and attraction. -/
theorem discreteMatrix {P A : Matrix ι ι ℝ} (pos : P.PosDef)
    (loss : (P - Aᵀ * P * A).PosDef) :
    (∀ ε : ℝ, 0 < ε → ∃ δ : ℝ, 0 < δ ∧ ∀ x, ‖x‖ < δ → ∀ n : ℕ,
      ‖(fun v => A *ᵥ v)^[n] x‖ < ε) ∧
    (∀ x, Tendsto (fun n : ℕ => (fun v => A *ᵥ v)^[n] x) atTop (𝓝 0)) := by
  refine strict (generator A) (energyContinuous P) (energyScale P) (energyPositive pos) ?_
  intro x hx
  exact sub_pos.mp ((oneStep P A x) ▸ energyPositive loss x hx :
    0 < energy P x - energy P (A *ᵥ x))

/-- The exponential acts on column vectors and exists for every real time. -/
def flow (A : Matrix ι ι ℝ) (x : ι → ℝ) (t : ℝ) : ι → ℝ :=
  exp (t • generator A) x

theorem flowStart (A : Matrix ι ι ℝ) (x : ι → ℝ) : flow A x 0 = x := by
  rw [flow, zero_smul, exp_zero]
  rfl

theorem flowDerivative (A : Matrix ι ι ℝ) (x : ι → ℝ) (t : ℝ) :
    HasDerivAt (flow A x) (A *ᵥ flow A x t) t := by
  have h := (hasDerivAt_exp_smul_const' (generator A) t).clm_apply (hasDerivAt_const t x)
  rw [map_zero, add_zero] at h
  exact h

theorem flowUnique (A : Matrix ι ι ℝ) (x : ι → ℝ) :
    ∃! u : ℝ → ι → ℝ, u 0 = x ∧ ∀ t, HasDerivAt u (A *ᵥ u t) t := by
  refine ⟨flow A x, ⟨flowStart A x, flowDerivative A x⟩, ?_⟩
  rintro y ⟨h,dy⟩
  exact ODE_solution_unique_univ (s := fun _ => Set.univ) (v := fun _ => generator A)
    (fun _ => (generator A).lipschitzWith.lipschitzOnWith)
    (fun t => ⟨dy t, Set.mem_univ _⟩)
    (fun t => ⟨flowDerivative A x t, Set.mem_univ _⟩) (h.trans (flowStart A x).symm)

/-- Differentiate the two factors separately. No symmetry is used here. -/
theorem energyDerivative (P A : Matrix ι ι ℝ) (x : ι → ℝ) (t : ℝ) :
    HasDerivAt (fun s => energy P (flow A x s))
      (-energy (-(Aᵀ * P + P * A)) (flow A x t)) t := by
  let u := flow A x
  have du : HasDerivAt u (A *ᵥ u t) t := flowDerivative A x t
  have pv : HasDerivAt (fun s => P *ᵥ u s) (P *ᵥ A *ᵥ u t) t :=
    (generator P).hasFDerivAt.comp_hasDerivAt t du
  unfold energy
  rw [neg_mulVec, dotProduct_neg, neg_neg, add_mulVec, dotProduct_add,
    ← mulVec_mulVec, ← mulVec_mulVec, dotProduct_mulVec _ Aᵀ, vecMul_transpose]
  simp only [dotProduct, ← Finset.sum_add_distrib]
  exact HasDerivAt.fun_sum (u := Finset.univ)
    (A := fun i s => u s i * (P *ᵥ u s) i)
    (A' := fun i => (A *ᵥ u t) i * (P *ᵥ u t) i + u t i * (P *ᵥ A *ᵥ u t) i)
    (fun i _ => (hasDerivAt_pi.mp du i).mul (hasDerivAt_pi.mp pv i))

/-- A single rate compares the two forms on the entire state space. -/
theorem comparison {P Q : Matrix ι ι ℝ} (pos : P.PosDef) (loss : Q.PosDef) :
    ∃ a : ℝ, 0 < a ∧ ∀ x, a * energy P x ≤ energy Q x := by
  rcases subsingleton_or_nontrivial (ι → ℝ) with small | large
  · exact ⟨1, one_pos, fun x => by simp [Subsingleton.elim x (0 : ι → ℝ), energy]⟩
  have nz (x : ι → ℝ) (h : x ∈ sphere (0 : ι → ℝ) 1) : x ≠ 0 := by
    intro h0
    simp [h0] at h
  have ct : ContinuousOn (energy Q / energy P) (sphere (0 : ι → ℝ) 1) :=
    (energyContinuous Q).continuousOn.div (energyContinuous P).continuousOn
      (fun x h => (energyPositive pos x (nz x h)).ne')
  obtain ⟨y,hy,minimal⟩ := (isCompact_sphere (0 : ι → ℝ) 1).exists_isMinOn
    (NormedSpace.sphere_nonempty.mpr zero_le_one) ct
  let a := energy Q y / energy P y
  refine ⟨a, div_pos (energyPositive loss y (nz y hy)) (energyPositive pos y (nz y hy)), ?_⟩
  intro x
  by_cases hx : x = 0
  · simp [hx, energy]
  have hn := norm_pos_iff.mpr hx
  have unit : ‖x‖⁻¹ • x ∈ sphere (0 : ι → ℝ) 1 := by
    rw [mem_sphere_zero_iff_norm, norm_smul, Real.norm_of_nonneg (by positivity),
      inv_mul_cancel₀ hn.ne']
  have h : a * energy P (‖x‖⁻¹ • x) ≤ energy Q (‖x‖⁻¹ • x) :=
    (le_div_iff₀ (energyPositive pos _ (nz _ unit))).mp (minimal unit)
  rw [energyScale, energyScale, mul_left_comm] at h
  exact le_of_mul_le_mul_left h (by positivity)

/-- The integrating factor is nonincreasing along each solution. -/
theorem decay {P A : Matrix ι ι ℝ} (pos : P.PosDef)
    (loss : (-(Aᵀ * P + P * A)).PosDef) :
    ∃ a : ℝ, 0 < a ∧ ∀ x t, 0 ≤ t →
      energy P (flow A x t) ≤ energy P x * Real.exp (-a * t) := by
  obtain ⟨a,ha,rate⟩ := comparison pos loss
  refine ⟨a,ha,?_⟩
  intro x t ht
  let f := fun s => energy P (flow A x s) * Real.exp (a*s)
  have df (s : ℝ) := (energyDerivative P A x s).fun_mul
    (((hasDerivAt_id' s).const_mul a).exp)
  have desc : Antitone f := by
    refine antitone_of_deriv_nonpos (fun s => (df s).differentiableAt) ?_
    intro s
    unfold f
    rw [(df s).deriv]
    have h := mul_le_mul_of_nonneg_right (rate (flow A x s)) (Real.exp_pos (a*s)).le
    linarith
  have h := desc ht
  dsimp [f] at h
  rw [flowStart, mul_zero, Real.exp_zero, mul_one] at h
  rw [neg_mul, Real.exp_neg, ← div_eq_mul_inv]
  exact (le_div_iff₀ (Real.exp_pos _)).mpr h

/-- Continuous-time Lyapunov stability at zero and global attraction.
    The strict inequality uses a sum, unlike the discrete-time product. -/
theorem continuousMatrix {P A : Matrix ι ι ℝ} (pos : P.PosDef)
    (loss : (-(Aᵀ * P + P * A)).PosDef) :
    (∀ ε : ℝ, 0 < ε → ∃ δ : ℝ, 0 < δ ∧ ∀ x, ‖x‖ < δ → ∀ t : ℝ, 0 ≤ t →
      ‖flow A x t‖ < ε) ∧
    (∀ x, Tendsto (flow A x) atTop (𝓝 0)) := by
  obtain ⟨a,ha,estimate⟩ := decay pos loss
  obtain ⟨c,hc,bound⟩ := lower (energyContinuous P) (energyScale P) (energyPositive pos)
  have nn (x : ι → ℝ) : 0 ≤ energy P x :=
    (mul_nonneg hc.le (sq_nonneg ‖x‖)).trans (bound x)
  constructor
  · intro ε he
    obtain ⟨δ,hd,small⟩ := Metric.continuousAt_iff.mp
      ((energyContinuous P).continuousAt (x := 0)) (c * ε^2) (by positivity)
    refine ⟨δ,hd,fun x hx t ht => ?_⟩
    have h := small (show dist x 0 < δ from by rwa [dist_zero_right])
    rw [Real.dist_eq, show energy P 0 = 0 by simp [energy], sub_zero, abs_of_nonneg (nn x)] at h
    have le := (estimate x t ht).trans (mul_le_of_le_one_right (nn x)
      (Real.exp_le_one_iff.mpr (mul_nonpos_of_nonpos_of_nonneg (neg_nonpos.mpr ha.le) ht)))
    have sq := lt_of_mul_lt_mul_left ((bound _).trans_lt (le.trans_lt h)) hc.le
    nlinarith
  · intro x
    have toZero : Tendsto (fun t : ℝ => Real.exp (-a * t)) atTop (𝓝 0) :=
      Real.tendsto_exp_atBot.comp (tendsto_id.const_mul_atTop_of_neg (neg_neg_of_pos ha))
    have top : Tendsto (fun t : ℝ => energy P x * Real.exp (-a * t) / c) atTop (𝓝 0) := by
      simpa using (toZero.const_mul (energy P x)).div_const c
    have sq : Tendsto (fun t : ℝ => ‖flow A x t‖^2) atTop (𝓝 0) := by
      refine tendsto_of_tendsto_of_tendsto_of_le_of_le' tendsto_const_nhds top
        (Eventually.of_forall fun _ => sq_nonneg _) ?_
      filter_upwards [eventually_ge_atTop (0 : ℝ)] with t ht
      exact (le_div_iff₀' hc).mpr ((bound _).trans (estimate x t ht))
    apply tendsto_zero_iff_norm_tendsto_zero.mpr
    simpa only [Real.sqrt_sq (norm_nonneg _), Real.sqrt_zero] using sq.sqrt

/-- The generator −I contracts in continuous time, but its discrete
    Lyapunov difference at P = I vanishes. -/
theorem negativeIdentity [DecidableEq ι] (x : ι → ℝ) :
    Tendsto (flow (-1) x) atTop (𝓝 0) ∧
    (1 : Matrix ι ι ℝ) - (-1 : Matrix ι ι ℝ)ᵀ * 1 * (-1) = 0 := by
  have loss : (-((-1 : Matrix ι ι ℝ)ᵀ * 1 + 1 * (-1))).PosDef := by
    simpa using ((PosDef.one : (1 : Matrix ι ι ℝ).PosDef).add PosDef.one)
  exact ⟨(continuousMatrix PosDef.one loss).2 x, by simp⟩

/-- A zero update reaches zero in one step. The same matrix as a generator
    keeps every state constant, so nonstrict continuous decrease is insufficient. -/
theorem clockFailure [DecidableEq ι] (x : ι → ℝ) (hx : x ≠ 0) :
    Tendsto (fun n : ℕ => (fun v => (0 : Matrix ι ι ℝ) *ᵥ v)^[n] x) atTop (𝓝 0) ∧
    (∀ t, flow 0 x t = x) ∧ ¬ Tendsto (flow 0 x) atTop (𝓝 0) := by
  have loss : ((1 : Matrix ι ι ℝ) - (0 : Matrix ι ι ℝ)ᵀ * 1 * 0).PosDef := by
    simpa using (PosDef.one : (1 : Matrix ι ι ℝ).PosDef)
  have same : flow 0 x = fun _ => x :=
    (flowUnique 0 x).unique ⟨flowStart 0 x, flowDerivative 0 x⟩
      ⟨rfl, fun t => by simpa using hasDerivAt_const t x⟩
  refine ⟨(discreteMatrix PosDef.one loss).2 x, fun t => congrFun same t, ?_⟩
  rw [same]
  exact fun h => hx (tendsto_nhds_unique tendsto_const_nhds h)


end
end NyeStack.Stability
```
