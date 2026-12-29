# Differentiating material and variational integrals

The material law uses C¹ density and C² motion in three Cartesian coordinates. Labels equal positions at observation. Integrals over moving regions use Lebesgue volume. A separate conditional lemma accepts signed pullback mass on compact sets. The variational law uses one coordinate and fixed endpoints.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.MeasureTheory.Function.Jacobian
import Mathlib.Analysis.InnerProductSpace.PiL2
import Mathlib.Analysis.Calculus.FDeriv.Symmetric
import Mathlib.Analysis.Calculus.ParametricIntegral
import Mathlib.Analysis.Calculus.Deriv.Prod
import Mathlib.Analysis.Calculus.Deriv.Comp
import Mathlib.LinearAlgebra.Matrix.Determinant.Basic
import Mathlib.Analysis.Normed.Module.FiniteDimension
import Mathlib.MeasureTheory.Integral.IntervalIntegral.IntegrationByParts
import Mathlib.Analysis.SpecialFunctions.Integrals.Basic
import Mathlib.MeasureTheory.Measure.OpenPos
import Mathlib.Tactic.FinCases
import Mathlib.Tactic.FunProp
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

namespace NyeStack.Continuum
open MeasureTheory Set Filter Metric
open scoped Topology
noncomputable section

/-- One compact-domain differentiation lemma for time evolution and variation. -/
theorem vary {X : Type*} [MeasurableSpace X] [TopologicalSpace X] [T2Space X]
    [OpensMeasurableSpace X] (μ : Measure X) [IsFiniteMeasureOnCompacts μ]
    {K : Set X} (hk : IsCompact K) {f g : ℝ → X → ℝ}
    (cf : Continuous (Function.uncurry f)) (cg : Continuous (Function.uncurry g))
    (d : ∀ s x, HasDerivAt (fun t => f t x) (g s x) s) :
    HasDerivAt (fun t => ∫ x in K, f t x ∂μ) (∫ x in K, g 0 x ∂μ) 0 := by
  let I := Icc (-1:ℝ) 1
  obtain ⟨B,hB⟩ := ((isCompact_Icc (a := (-1:ℝ)) (b := 1)).prod hk).exists_bound_of_continuousOn
    cg.continuousOn
  have c (s : ℝ) : Continuous (f s) := cf.comp (continuous_const.prodMk continuous_id)
  have c' : Continuous (g 0) := cg.comp (continuous_const.prodMk continuous_id)
  have bound : IntegrableOn (fun _ : X => B) K μ :=
    continuousOn_const.integrableOn_compact hk
  exact (hasDerivAt_integral_of_dominated_loc_of_deriv_le (F := f) (F' := g)
    (s := I) (Icc_mem_nhds (by norm_num) (by norm_num))
    (Eventually.of_forall fun t => (c t).aestronglyMeasurable)
    ((c 0).continuousOn.integrableOn_compact hk) c'.aestronglyMeasurable
    ((ae_restrict_mem hk.measurableSet).mono fun x hx t ht => hB (t,x) ⟨ht,hx⟩)
    bound (Eventually.of_forall fun x s _ => d s x)).2

/-- An interior nonzero residual would have positive weighted square integral.
    The weight guarantees zero endpoint displacement. -/
theorem fundamental {a b : ℝ} (ab : a < b) {R : ℝ → ℝ} (smooth : ContDiff ℝ 1 R)
    (test : ∀ η : ℝ → ℝ, ContDiff ℝ 1 η → η a = 0 → η b = 0 →
      (∫ t in a..b, R t * η t) = 0) : ∀ x ∈ Ioo a b, R x = 0 := by
  let η := fun t => (t-a)*(b-t)*R t
  have c : ContDiff ℝ 1 η := by unfold η; fun_prop
  have zero := test η c (by simp [η]) (by simp [η])
  intro x hx
  by_contra bad
  have h : 0 < ∫ t in a..b, R t * η t := by
    apply intervalIntegral.integral_pos ab (smooth.continuous.mul c.continuous).continuousOn
    · intro t ht
      dsimp [η]
      rw [show R t * ((t-a)*(b-t)*R t) = (t-a)*(b-t)*(R t)^2 by ring]
      exact mul_nonneg (mul_nonneg (sub_nonneg.mpr ht.1.le) (sub_nonneg.mpr ht.2)) (sq_nonneg _)
    refine ⟨x, Ioo_subset_Icc_self hx, ?_⟩
    dsimp [η]
    rw [show R x * ((x-a)*(b-x)*R x) = (x-a)*(b-x)*(R x)^2 by ring]
    exact mul_pos (mul_pos (sub_pos.mpr hx.1) (sub_pos.mpr hx.2)) (sq_pos_of_ne_zero bad)
  exact h.ne' zero

/-- L, partial derivatives in position and velocity, and the directional derivative rule. -/
structure Action where
  L : ℝ × ℝ × ℝ → ℝ
  Q : ℝ × ℝ × ℝ → ℝ
  P : ℝ × ℝ × ℝ → ℝ
  cL : Continuous L
  cQ : Continuous Q
  cP : Continuous P
  chain : ∀ t x v u w s,
    HasDerivAt (fun r : ℝ => L (t,x+r*u,v+r*w))
      (Q (t,x+s*u,v+s*w)*u + P (t,x+s*u,v+s*w)*w) s

def stationary (A : Action) (a b : ℝ) (q v : ℝ → ℝ) :=
  ∀ η : ℝ → ℝ, ContDiff ℝ 1 η → η a = 0 → η b = 0 →
    (∀ t s : ℝ, HasDerivAt (fun x => q x + s*η x) (v t + s*deriv η t) t) →
    HasDerivAt (fun s : ℝ => ∫ t in Icc a b, A.L (t,q t+s*η t,v t+s*deriv η t)) 0 0

/-- Fixed endpoints, one coordinate. The residual is C¹ so that its
    weighted copy belongs to the admitted variation class. -/
theorem eulerLagrange (A : Action) {a b : ℝ} (ab : a < b)
    {q v p : ℝ → ℝ} (dq : ∀ t, HasDerivAt q (v t) t) (cv : Continuous v)
    (dp : ∀ t, HasDerivAt (fun u => A.P (u,q u,v u)) (p t) t) (cp : Continuous p)
    (smooth : ContDiff ℝ 1 (fun t => A.Q (t,q t,v t) - p t))
    (h : stationary A a b q v) :
    ∀ t ∈ Ioo a b, A.Q (t,q t,v t) = p t := by
  have cq : Continuous q := continuous_iff_continuousAt.mpr fun t => (dq t).continuousAt
  have cP := A.cP
  have cQ := A.cQ
  have cL := A.cL
  have weak (η : ℝ → ℝ) (cη : ContDiff ℝ 1 η) (ha : η a = 0) (hb : η b = 0) :
      (∫ t in a..b, (A.Q (t,q t,v t) - p t) * η t) = 0 := by
    have dη (t : ℝ) := ((cη.differentiable one_ne_zero) t).hasDerivAt
    have c := cη.continuous
    have cd := cη.continuous_deriv le_rfl
    have stat := h η cη ha hb (fun t s => (dq t).add ((dη t).const_mul s))
    let path := fun s t : ℝ => (t,q t+s*η t,v t+s*deriv η t)
    have pathC : Continuous (Function.uncurry path) := by unfold Function.uncurry path; fun_prop
    have diff := vary volume (isCompact_Icc (a := a) (b := b))
      (f := fun s t => A.L (path s t))
      (g := fun s t => A.Q (path s t)*η t + A.P (path s t)*deriv η t)
      (cL.comp pathC) (((cQ.comp pathC).mul (c.comp continuous_snd)).add
        ((cP.comp pathC).mul (cd.comp continuous_snd)))
      (fun s t => A.chain t (q t) (v t) (η t) (deriv η t) s)
    have first := diff.unique stat
    simp only [path,zero_mul,add_zero,integral_Icc_eq_integral_Ioc,
      ← intervalIntegral.integral_of_le ab.le] at first
    have cu : Continuous (fun t => A.Q (t,q t,v t)) := by fun_prop
    have cw : Continuous (fun t => A.P (t,q t,v t)) := by fun_prop
    rw [intervalIntegral.integral_add (f := fun t => A.Q (t,q t,v t)*η t)
      (g := fun t => A.P (t,q t,v t)*deriv η t) ((cu.mul c).intervalIntegrable _ _)
      ((cw.mul cd).intervalIntegrable _ _),
      intervalIntegral.integral_mul_deriv_eq_deriv_mul (fun t _ => dp t) (fun t _ => dη t)
      (cp.intervalIntegrable _ _) (cd.intervalIntegrable _ _),ha,hb,mul_zero,mul_zero,
      sub_zero,zero_sub, ← sub_eq_add_neg] at first
    simp only [sub_mul]
    rw [intervalIntegral.integral_sub (f := fun t => A.Q (t,q t,v t)*η t)
      (g := fun t => p t*η t) ((cu.mul c).intervalIntegrable _ _)
      ((cp.mul c).intervalIntegrable _ _)]
    exact first
  exact fun x hx => sub_eq_zero.mp (fundamental ab smooth weak x hx)

/-- Removing the endpoint restriction leaves the boundary term. -/
theorem freeEndpoint :
    let η := fun t : ℝ => t
    (∫ t in (0:ℝ)..1, 1 * deriv η t) ≠ 0 := by
  norm_num [intervalIntegral.integral_const]

/-- Cancellation on the entire interval alone does not localize a balance. -/
theorem oneRegion :
    (∫ t in (-1:ℝ)..1, t) = 0 ∧ (fun t : ℝ => t) (1/2) ≠ 0 := by
  norm_num [integral_id]

section Local
variable {X : Type*} [MetricSpace X] [MeasurableSpace X] [OpensMeasurableSpace X] [ProperSpace X]
variable (μ : Measure X) [IsFiniteMeasureOnCompacts μ] [μ.IsOpenPosMeasure]

theorem noPositive {g : X → ℝ} (c : Continuous g)
    (h : ∀ K, IsCompact K → (∫ u in K, g u ∂μ) = 0) (x : X) : g x ≤ 0 := by
  by_contra! pos
  obtain ⟨r,hr,ball⟩ := nhds_basis_closedBall.mem_iff.mp
    (c.continuousAt (x := x) (Ioi_mem_nhds pos))
  have gt (u) (hu : u ∈ closedBall x r) : 0 < g u := ball hu
  have nn : 0 ≤ᵐ[μ.restrict (closedBall x r)] g :=
    (ae_restrict_mem measurableSet_closedBall).mono fun u hu => (gt u hu).le
  have b : 0 < ∫ u in closedBall x r, g u ∂μ := by
    apply (setIntegral_pos_iff_support_of_nonneg_ae nn
      (c.continuousOn.integrableOn_compact (isCompact_closedBall x r))).mpr
    exact (measure_closedBall_pos μ x hr).trans_le (measure_mono fun u hu =>
      ⟨(gt u hu).ne',hu⟩)
  exact b.ne' (h _ (isCompact_closedBall _ _))

theorem localize {g : X → ℝ} (c : Continuous g)
    (h : ∀ K, IsCompact K → (∫ u in K, g u ∂μ) = 0) (x : X) : g x = 0 := by
  have neg := noPositive μ (g := fun u => -g u) c.neg
    (fun K hk => by rw [integral_neg,h K hk,neg_zero]) x
  exact le_antisymm (noPositive μ c h x) (neg_nonpos.mp neg)

end Local

abbrev Space := Fin 3 → ℝ
abbrev Mat := Matrix (Fin 3) (Fin 3) ℝ
def grad (v : Space → Space) : Space → Mat :=
  fun x i j => fderiv ℝ v x (Pi.single j 1) i

def div (v : Space → Space) (x : Space) :=
  grad v x 0 0 + grad v x 1 1 + grad v x 2 2

theorem jacobian {A : ℝ → Mat} {B : Mat} (base : A 0 = 1)
    (d : ∀ i j, HasDerivAt (fun s => A s i j) (B i j) 0) :
    HasDerivAt (fun t => (A t).det) (B 0 0 + B 1 1 + B 2 2) 0 := by
  have part (j k l) := ((d 0 j).mul (d 1 k)).mul (d 2 l)
  have total := (((((part 0 1 2).sub (part 0 2 1)).sub (part 1 0 2)).add
    (part 1 2 0)).add (part 2 0 1)).sub (part 2 1 0)
  simp only [Matrix.det_fin_three]
  convert total using 1
  norm_num [base,Matrix.one_apply]

/-- Material coordinates are reset to the observation time. Equality of
    mixed derivatives is explicit in 'mixed'. The transported mass is the
    density pulled back against the signed volume element of the flow. -/
def transported (ρ : ℝ × Space → ℝ) (φ : ℝ → Space → Space) (s : ℝ) (x : Space) :=
  ρ (s,φ s x) * (grad (φ s) x).det

/-- The pointwise calculation is independent of the family of material test regions. -/
theorem fromRate
    (ρ : ℝ × Space → ℝ) (φ : ℝ → Space → Space) (v : Space → Space)
    (start : φ 0 = id) (dφ : ∀ x, HasDerivAt (fun t => φ t x) (v x) 0)
    (mixed : ∀ x i j, HasDerivAt (fun t => grad (φ t) x i j) (grad v x i j) 0)
    (spatial : ∀ x, DifferentiableAt ℝ v x)
    (dρ : ∀ x, DifferentiableAt ℝ ρ (0,x))
    {g : ℝ → Space → ℝ}
    (dg : ∀ s x, HasDerivAt (fun t => transported ρ φ t x) (g s x) s)
    (x : Space) :
    fderiv ℝ ρ (0,x) (1,0) + div (fun z => ρ (0,z) • v z) x = g 0 x := by
  have j0 : grad (φ 0) x = 1 := by
    rw [start]
    ext i j
    simp [grad,Matrix.one_apply,Pi.single_apply]
  have dJ := jacobian (A := fun t => grad (φ t) x) j0 (mixed x)
  have u : HasFDerivAt ρ (fderiv ℝ ρ (0,x)) (0, φ 0 x) := by
    rw [start]; exact (dρ x).hasFDerivAt
  have along := u.comp_hasDerivAt 0 ((hasDerivAt_id' (0:ℝ)).prodMk (dφ x))
  have law := (along.mul dJ).unique (dg 0 x)
  simp only [Function.comp_apply,j0,Matrix.det_one,mul_one] at law
  simp only [start,id_eq] at law
  have embed := (hasFDerivAt_const (𝕜 := ℝ) (0:ℝ) x).prodMk (hasFDerivAt_id (𝕜 := ℝ) x)
  have product := ((dρ x).hasFDerivAt.comp x embed).smul (spatial x).hasFDerivAt
  change HasFDerivAt (fun z => ρ (0,z) • v z) _ x at product
  unfold div grad
  rw [product.fderiv]
  have split : (1,v x) = (1,(0:Space)) + ((0:ℝ),v x) := by simp
  rw [split,map_add] at law
  have expand : (0,v x) = v x 0 • ((0:ℝ), (Pi.single 0 (1:ℝ) : Space)) +
      v x 1 • ((0:ℝ), (Pi.single 1 (1:ℝ) : Space)) +
      v x 2 • ((0:ℝ), (Pi.single 2 (1:ℝ) : Space)) := by
    ext i <;> simp [Pi.single_apply]
    fin_cases i <;> norm_num
  rw [expand,map_add,map_add,map_smul,map_smul,map_smul] at law
  simp [grad, smul_eq_mul] at law ⊢
  linarith

theorem continuity (μ : Measure Space) [IsFiniteMeasureOnCompacts μ] [μ.IsOpenPosMeasure]
    (ρ : ℝ × Space → ℝ) (φ : ℝ → Space → Space) (v : Space → Space)
    (start : φ 0 = id) (dφ : ∀ x, HasDerivAt (fun t => φ t x) (v x) 0)
    (mixed : ∀ x i j, HasDerivAt (fun t => grad (φ t) x i j) (grad v x i j) 0)
    (spatial : ∀ x, DifferentiableAt ℝ v x)
    (dρ : ∀ x, DifferentiableAt ℝ ρ (0,x))
    (cf : Continuous (Function.uncurry (transported ρ φ)))
    {g : ℝ → Space → ℝ} (cg : Continuous (Function.uncurry g))
    (dg : ∀ s x, HasDerivAt (fun t => transported ρ φ t x) (g s x) s)
    (mass : ∀ K, IsCompact K → (fun t => ∫ x in K, transported ρ φ t x ∂μ)
      =ᶠ[𝓝 0] (fun _ => ∫ x in K, ρ (0,x) ∂μ)) (x : Space) :
    fderiv ℝ ρ (0,x) (1,0) + div (fun z => ρ (0,z) • v z) x = 0 := by
  have residual : g 0 x = 0 := by
    refine localize μ (g := g 0) (cg.comp (continuous_const.prodMk continuous_id)) ?_ x
    intro K hk
    exact (vary μ hk cf cg dg).unique
      ((hasDerivAt_const (0:ℝ) _).congr_of_eventuallyEq (mass K hk))
  exact (fromRate ρ φ v start dφ mixed spatial dρ dg x).trans residual

/-! ### Observing physical mass on moving balls

The coordinate functions use a finite product norm. Pulling back the Euclidean metric
chooses round material regions without changing the coordinates or the volume measure.
-/

def euclidean : Space ≃ₜ EuclideanSpace ℝ (Fin 3) :=
  (PiLp.continuousLinearEquiv 2 ℝ (fun _ : Fin 3 => ℝ)).symm.toHomeomorph

def region (p : Space) (r : ℝ) : Set Space :=
  euclidean ⁻¹' closedBall (euclidean p) r

theorem regionCompact (p : Space) (r : ℝ) : IsCompact (region p r) :=
  euclidean.isCompact_preimage.mpr (isCompact_closedBall _ _)

theorem regionPositive (p : Space) {r : ℝ} (hr : 0 < r) :
    0 < volume (region p r) := by
  have h : 0 < volume (euclidean ⁻¹' ball (euclidean p) r) :=
    (isOpen_ball.preimage euclidean.continuous).measure_pos volume
      ⟨p, show euclidean p ∈ ball (euclidean p) r from mem_ball_self hr⟩
  exact h.trans_le (measure_mono (preimage_mono ball_subset_closedBall))

theorem regionSmall {p : Space} {U : Set Space} (hu : U ∈ 𝓝 p) :
    ∃ r > 0, region p r ⊆ U := by
  have h : euclidean.symm ⁻¹' U ∈ 𝓝 (euclidean p) :=
    euclidean.symm.continuous.continuousAt (by simpa using hu)
  obtain ⟨r, hr, hsub⟩ := nhds_basis_closedBall.mem_iff.mp h
  refine ⟨r, hr, fun y hy => ?_⟩
  have hy' : euclidean.symm (euclidean y) ∈ U := hsub hy
  simpa using hy'

theorem noPositiveRegion {g : Space → ℝ} (c : Continuous g)
    (h : ∀ p r, 0 < r → (∫ y in region p r, g y) = 0) (x : Space) :
    g x ≤ 0 := by
  by_contra! pos
  obtain ⟨r, hr, hsub⟩ := regionSmall (c.continuousAt (x := x) (Ioi_mem_nhds pos))
  have gt (u) (hu : u ∈ region x r) : 0 < g u := hsub hu
  have nn : 0 ≤ᵐ[volume.restrict (region x r)] g :=
    (ae_restrict_mem (regionCompact x r).measurableSet).mono fun u hu => (gt u hu).le
  have b : 0 < ∫ u in region x r, g u := by
    apply (setIntegral_pos_iff_support_of_nonneg_ae nn
      (c.continuousOn.integrableOn_compact (regionCompact x r))).mpr
    exact (regionPositive x hr).trans_le (measure_mono fun u hu => ⟨(gt u hu).ne',hu⟩)
  exact b.ne' (h x r hr)

theorem localizeRegions {g : Space → ℝ} (c : Continuous g)
    (h : ∀ p r, 0 < r → (∫ y in region p r, g y) = 0) (x : Space) :
    g x = 0 := by
  have neg := noPositiveRegion (g := fun u => -g u) c.neg
    (fun p r hr => by rw [integral_neg,h p r hr,neg_zero]) x
  exact le_antisymm (noPositiveRegion c h x) (neg_nonpos.mp neg)

/-- The absolute determinant is essential for change of variables. The sign may be
removed only after orientation has been established on the specific region. -/
theorem massImage {f : Space → Space} {K : Set Space} (hk : MeasurableSet K)
    (hf : Differentiable ℝ f) (hinj : InjOn f K) (g : Space → ℝ) :
    (∫ y in f '' K, g y) = ∫ x in K, g (f x) * |(grad f x).det| := by
  rw [integral_image_eq_integral_abs_det_fderiv_smul volume hk
    (fun x _ => (hf x).hasFDerivAt.hasFDerivWithinAt) hinj]
  apply setIntegral_congr_fun hk
  intro x _
  have e : (grad f x).det = (fderiv ℝ f x).det :=
    LinearMap.det_toMatrix' (fderiv ℝ f x).toLinearMap
  dsimp only
  rw [e, smul_eq_mul, mul_comm]

abbrev Event := ℝ × Space

def slice (φ : Event → Space) (t : ℝ) (x : Space) : Space := φ (t,x)

def direction (φ : Event → Space) (w : Event) (z : Event) : Space :=
  fderiv ℝ φ z w

def velocity (φ : Event → Space) : Space → Space :=
  slice (direction φ (1,0)) 0

variable {φ : Event → Space} {ρ : Event → ℝ}

theorem timeRate {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    {f : Event → E} (h : ContDiff ℝ 1 f) (s : ℝ) (x : Space) :
    HasDerivAt (fun t => f (t,x)) (fderiv ℝ f (s,x) (1,0)) s :=
  (h.differentiable one_ne_zero (s,x)).hasFDerivAt.comp_hasDerivAt s
    ((hasDerivAt_id' s).prodMk (hasDerivAt_const s x))

theorem sliceSmooth (h : ContDiff ℝ 1 φ) (s : ℝ) :
    ContDiff ℝ 1 (slice φ s) :=
  h.comp (contDiff_const.prodMk contDiff_id)

theorem sliceRate (h : ContDiff ℝ 1 φ) (s : ℝ) (x w : Space) :
    fderiv ℝ (slice φ s) x w = fderiv ℝ φ (s,x) (0,w) := by
  have emb := (hasFDerivAt_const (𝕜 := ℝ) s x).prodMk (hasFDerivAt_id (𝕜 := ℝ) x)
  have hh := (h.differentiable one_ne_zero (s,x)).hasFDerivAt.comp x emb
  change fderiv ℝ (φ ∘ (fun y => (s,y))) x w = _
  rw [hh.fderiv]
  rfl

theorem directionSmooth (h : ContDiff ℝ 2 φ) (w : Event) :
    ContDiff ℝ 1 (direction φ w) :=
  (h.fderiv_right (m := 1) le_rfl).clm_apply contDiff_const

/-- The second Fréchet derivative evaluated first on u and then on w. -/
abbrev secondDifferential {E F : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
    [NormedAddCommGroup F] [NormedSpace ℝ F] (f : E → F) (z u w : E) : F :=
  fderiv ℝ (fderiv ℝ f) z u w

theorem directionRate (h : ContDiff ℝ 2 φ) (z u w : Event) :
    fderiv ℝ (direction φ w) z u = secondDifferential φ z u w := by
  have hd := ((h.fderiv_right (m := 1) le_rfl).differentiable one_ne_zero z).hasFDerivAt
  have hc := hd.clm_apply (hasFDerivAt_const (𝕜 := ℝ) w z)
  unfold direction secondDifferential
  rw [hc.fderiv]
  change fderiv ℝ φ z 0 + fderiv ℝ (fderiv ℝ φ) z u w = _
  rw [map_zero, zero_add]

/-- Commuting time and space derivatives is a consequence of C² regularity. -/
theorem mixedRate (h : ContDiff ℝ 2 φ) (x : Space) (i j : Fin 3) :
    HasDerivAt (fun t => grad (slice φ t) x i j) (grad (velocity φ) x i j) 0 := by
  let e : Space := Pi.single j 1
  have hd := timeRate (directionSmooth h (0,e)) 0 x
  have hs := (h.contDiffAt (x := ((0 : ℝ),x))).isSymmSndFDerivAt (by norm_num)
  have eq : fderiv ℝ (direction φ (0,e)) (0,x) (1,0) = fderiv ℝ (velocity φ) x e := by
    rw [velocity, sliceRate (directionSmooth h _), directionRate h, directionRate h]
    exact hs.eq _ _
  rw [eq] at hd
  have he := (hasFDerivAt_apply (𝕜 := ℝ) i (direction φ (0,e) (0,x))).comp_hasDerivAt 0 hd
  simp only [grad, sliceRate (h.of_le (by norm_num))]
  exact he

theorem detSmooth (h : ContDiff ℝ 2 φ) :
    ContDiff ℝ 1 (fun z : Event => (grad (slice φ z.1) z.2).det) := by
  have entry (i j : Fin 3) :
      ContDiff ℝ 1 (fun z : Event => grad (slice φ z.1) z.2 i j) := by
    simp only [grad, sliceRate (h.of_le (by norm_num))]
    exact (contDiff_apply ℝ (fun _ : Fin 3 => ℝ) i).comp
      (directionSmooth h (0,Pi.single j 1))
  have part (j k l : Fin 3) := ((entry 0 j).mul (entry 1 k)).mul (entry 2 l)
  simp only [Matrix.det_fin_three]
  exact (((((part 0 1 2).sub (part 0 2 1)).sub (part 1 0 2)).add
    (part 1 2 0)).add (part 2 0 1)).sub (part 2 1 0)

theorem pullbackSmooth (h : ContDiff ℝ 2 φ) (c : ContDiff ℝ 1 ρ) :
    ContDiff ℝ 1 (Function.uncurry (transported ρ (slice φ))) :=
  (c.comp (contDiff_fst.prodMk (h.of_le (by norm_num)))).mul (detSmooth h)

theorem uniformNear {E : Type*} [TopologicalSpace E] {K : Set E} (hk : IsCompact K)
    {U : Set (ℝ × E)} (ho : IsOpen U) (h0 : ∀ x ∈ K, (0,x) ∈ U) :
    ∀ᶠ t in 𝓝 (0 : ℝ), ∀ x ∈ K, (t,x) ∈ U := by
  have hi : ({0} : Set ℝ) ×ˢ K ⊆ U := by
    rintro ⟨t,x⟩ ⟨ht,hx⟩
    change t = 0 at ht
    subst t
    exact h0 x hx
  obtain ⟨V,W,oV,_,hV,hW,hsub⟩ := generalized_tube_lemma isCompact_singleton hk ho hi
  have hv : (0:ℝ) ∈ V := hV (mem_singleton _)
  filter_upwards [oV.mem_nhds hv] with t ht
  exact fun _ hx => hsub ⟨ht, hW hx⟩

theorem initialGradient (start : slice φ 0 = id) (x : Space) :
    grad (slice φ 0) x = 1 := by
  rw [start]
  ext i j
  simp [grad,Matrix.one_apply,Pi.single_apply]

/-- Identity at the observation time and compactness give a common interval of
positive determinant on each test region. -/
theorem positiveNear (h : ContDiff ℝ 2 φ) (start : slice φ 0 = id)
    {K : Set Space} (hk : IsCompact K) :
    ∀ᶠ t in 𝓝 (0 : ℝ), ∀ x ∈ K, 0 < (grad (slice φ t) x).det := by
  have ho : IsOpen {z : Event | 0 < (grad (slice φ z.1) z.2).det} :=
    isOpen_lt continuous_const (detSmooth h).continuous
  refine uniformNear hk ho fun x _ => ?_
  change 0 < (grad (slice φ 0) x).det
  rw [initialGradient start, Matrix.det_one]
  exact one_pos

theorem derivativeContinuous (h : ContDiff ℝ 1 φ) :
    Continuous (fun z : Event => fderiv ℝ (slice φ z.1) z.2) := by
  let J : Space →L[ℝ] Event := (0 : Space →L[ℝ] ℝ).prod (ContinuousLinearMap.id ℝ Space)
  have he : (fun z : Event => fderiv ℝ (slice φ z.1) z.2) =
      fun z => (fderiv ℝ φ z).comp J := by
    funext z
    ext w i
    rw [sliceRate h]
    rfl
  rw [he]
  exact (h.continuous_fderiv one_ne_zero).clm_comp continuous_const

theorem closeToIdentity {f : Space → Space} {D : Set Space} (cv : Convex ℝ D)
    (df : Differentiable ℝ f)
    (near : ∀ x ∈ D, ‖fderiv ℝ f x - ContinuousLinearMap.id ℝ Space‖ < 1 / 2) :
    InjOn f D := by
  intro x hx y hy eq
  have h := cv.norm_image_sub_le_of_norm_fderiv_le' (fun z _ => df z)
    (fun z hz => (near z hz).le) hx hy
  rw [eq, sub_self, zero_sub, norm_neg] at h
  change ‖y - x‖ ≤ 1 / 2 * ‖y - x‖ at h
  exact (sub_eq_zero.mp (norm_eq_zero.mp (by linarith [norm_nonneg (y-x)]))).symm

/-- A compact region stays free of overlaps near the reset time. The enclosing
convex ball is used solely for the mean value estimate. -/
theorem injectiveNear (h : ContDiff ℝ 1 φ) (start : slice φ 0 = id)
    {K : Set Space} (hk : IsCompact K) :
    ∀ᶠ t in 𝓝 (0 : ℝ), InjOn (slice φ t) K := by
  obtain ⟨r,hr⟩ := hk.isBounded.subset_closedBall (0 : Space)
  have ho : IsOpen {z : Event | ‖fderiv ℝ (slice φ z.1) z.2 -
      ContinuousLinearMap.id ℝ Space‖ < 1 / 2} :=
    isOpen_lt ((derivativeContinuous h).sub continuous_const).norm continuous_const
  have hn := uniformNear (isCompact_closedBall (0 : Space) r) ho (fun x _ => by
    change ‖fderiv ℝ (slice φ 0) x - ContinuousLinearMap.id ℝ Space‖ < 1 / 2
    rw [start, fderiv_id, sub_self, norm_zero]
    norm_num)
  filter_upwards [hn] with t ht
  exact (closeToIdentity (convex_closedBall _ _) ((sliceSmooth h t).differentiable
    one_ne_zero) ht).mono hr

/-- Physical mass is measured over the image, using the ordinary positive volume. -/
def imageMass (ρ : Event → ℝ) (φ : Event → Space) (K : Set Space) (s : ℝ) : ℝ :=
  ∫ y in slice φ s '' K, ρ (s,y)

theorem pullbackNear (ρ : Event → ℝ) (h : ContDiff ℝ 2 φ) (start : slice φ 0 = id)
    {K : Set Space} (hk : IsCompact K) :
    imageMass ρ φ K =ᶠ[𝓝 0] (fun t => ∫ x in K, transported ρ (slice φ) t x) := by
  filter_upwards [injectiveNear (h.of_le (by norm_num)) start hk, positiveNear h start hk] with t hi hp
  change (∫ y in slice φ t '' K, ρ (t,y)) = _
  rw [massImage hk.measurableSet ((sliceSmooth (h.of_le (by norm_num)) t).differentiable
    one_ne_zero) hi]
  apply setIntegral_congr_fun hk.measurableSet
  intro x hx
  simp only [transported, abs_of_pos (hp x hx)]

def massRate (ρ : Event → ℝ) (φ : Event → Space) (t : ℝ) (x : Space) : ℝ :=
  fderiv ℝ (Function.uncurry (transported ρ (slice φ))) (t,x) (1,0)

theorem rateContinuous (h : ContDiff ℝ 2 φ) (c : ContDiff ℝ 1 ρ) :
    Continuous (Function.uncurry (massRate ρ φ)) :=
  ((pullbackSmooth h c).continuous_fderiv one_ne_zero).clm_apply continuous_const

theorem rateDerivative (h : ContDiff ℝ 2 φ) (c : ContDiff ℝ 1 ρ) (t : ℝ) (x : Space) :
    HasDerivAt (fun s => transported ρ (slice φ) s x) (massRate ρ φ t x) t :=
  timeRate (pullbackSmooth h c) t x

theorem imageVariation (h : ContDiff ℝ 2 φ) (c : ContDiff ℝ 1 ρ)
    (start : slice φ 0 = id) {K : Set Space} (hk : IsCompact K) :
    HasDerivAt (imageMass ρ φ K) (∫ x in K, massRate ρ φ 0 x) 0 :=
  (vary volume hk (pullbackSmooth h c).continuous (rateContinuous h c) (rateDerivative h c)).congr_of_eventuallyEq
    (pullbackNear ρ h start hk)

/-- A neighborhood may be chosen separately for every material ball. -/
def Conserves (ρ : Event → ℝ) (φ : Event → Space) : Prop :=
  ∀ p r, 0 < r → imageMass ρ φ (region p r) =ᶠ[𝓝 0]
    (fun _ => ∫ x in region p r, ρ (0,x))

theorem atReset {f : ℝ → Space → ℝ} (h : Continuous (Function.uncurry f)) :
    Continuous (f 0) :=
  h.comp (show Continuous (fun y : Space => ((0 : ℝ),y)) from
    continuous_const.prodMk continuous_id)

theorem pointwiseRate (h : ContDiff ℝ 2 φ) (c : ContDiff ℝ 1 ρ)
    (start : slice φ 0 = id) (x : Space) :
    fderiv ℝ ρ (0,x) (1,0) + div (fun z => ρ (0,z) • velocity φ z) x =
      massRate ρ φ 0 x := by
  have h1 : ContDiff ℝ 1 φ := h.of_le (by norm_num)
  have ht0 : ∀ y, HasDerivAt (fun t => slice φ t y) (velocity φ y) 0 := timeRate h1 0
  have dv : Differentiable ℝ (velocity φ) :=
    (sliceSmooth (directionSmooth h (1,0)) 0).differentiable one_ne_zero
  exact fromRate ρ (slice φ) (velocity φ) start ht0 (mixedRate h) dv
    (fun y => c.differentiable one_ne_zero (0,y)) (g := massRate ρ φ)
    (rateDerivative h c) x

/-- The volume form of the transport theorem on arbitrary compact regions. -/
theorem compactTransport (h : ContDiff ℝ 2 φ) (c : ContDiff ℝ 1 ρ)
    (start : slice φ 0 = id) {K : Set Space} (hk : IsCompact K) :
    HasDerivAt (imageMass ρ φ K)
      (∫ x in K, fderiv ℝ ρ (0,x) (1,0) + div (fun z => ρ (0,z) • velocity φ z) x) 0 := by
  simp_rw [pointwiseRate h c start]
  exact imageVariation h c start hk

/-- A zero mass derivative for every material ball already suffices. -/
theorem localContinuity (h : ContDiff ℝ 2 φ) (c : ContDiff ℝ 1 ρ)
    (start : slice φ 0 = id)
    (mass : ∀ p r, 0 < r → HasDerivAt (imageMass ρ φ (region p r)) 0 0) (x : Space) :
    fderiv ℝ ρ (0,x) (1,0) + div (fun z => ρ (0,z) • velocity φ z) x = 0 := by
  have hr := atReset (rateContinuous h c)
  have hz : ∀ p r, 0 < r → (∫ y in region p r, massRate ρ φ 0 y) = 0 :=
    fun p r hpos => (imageVariation h c start (regionCompact p r)).unique (mass p r hpos)
  have residual := localizeRegions hr hz x
  exact (pointwiseRate h c start x).trans residual

/-- This is an equivalence of instantaneous statements. Zero derivative at a
single time does not imply conservation throughout a time interval. -/
theorem instantaneousIff (h : ContDiff ℝ 2 φ) (c : ContDiff ℝ 1 ρ)
    (start : slice φ 0 = id) :
    (∀ p r, 0 < r → HasDerivAt (imageMass ρ φ (region p r)) 0 0) ↔
    ∀ x, fderiv ℝ ρ (0,x) (1,0) + div (fun z => ρ (0,z) • velocity φ z) x = 0 := by
  refine ⟨localContinuity h c start, fun eq p r _ => ?_⟩
  have hv := compactTransport h c start (regionCompact p r)
  simpa only [eq, integral_zero] using hv

/-- In Cartesian coordinates, conservation of physical mass over the moving
images of round regions implies the local continuity equation at each point. -/
theorem materialContinuity (h : ContDiff ℝ 2 φ) (c : ContDiff ℝ 1 ρ)
    (start : slice φ 0 = id) (mass : Conserves ρ φ) (x : Space) :
    fderiv ℝ ρ (0,x) (1,0) + div (fun z => ρ (0,z) • velocity φ z) x = 0 :=
  localContinuity h c start (fun p r hr =>
    (hasDerivAt_const (0 : ℝ) _).congr_of_eventuallyEq (mass p r hr)) x

/-- The chosen origin of time is immaterial. Use labels equal to current positions
at the arbitrary observation time τ. -/
theorem materialAt (τ : ℝ) (h : ContDiff ℝ 2 φ) (c : ContDiff ℝ 1 ρ)
    (start : slice φ τ = id)
    (mass : ∀ p r, 0 < r → imageMass ρ φ (region p r) =ᶠ[𝓝 τ]
      (fun _ => ∫ x in region p r, ρ (τ,x))) (x : Space) :
    fderiv ℝ ρ (τ,x) (1,0) +
      div (fun z => ρ (τ,z) • fderiv ℝ φ (τ,z) (1,0)) x = 0 := by
  let R : Event → Event := fun z => (τ, (0 : Space)) + z
  have hR : ContDiff ℝ 2 R := contDiff_const.add contDiff_id
  have base (y : Space) : R (0,y) = (τ,y) := by simp [R]
  have beginFlow : slice (φ ∘ R) 0 = id := by
    funext y
    change φ (R (0,y)) = y
    rw [base]
    exact congrFun start y
  have law : Conserves (ρ ∘ R) (φ ∘ R) := by
    intro p r hr
    have ht : Tendsto (fun t : ℝ => τ+t) (𝓝 0) (𝓝 τ) := by
      have hτ : ContinuousAt (fun t : ℝ => τ+t) 0 := continuousAt_const.add continuousAt_id
      simpa using hτ.tendsto
    filter_upwards [ht.eventually (mass p r hr)] with t hm
    have rel : slice (φ ∘ R) t = slice φ (τ+t) := by
      funext y
      simp [slice,R]
    simp only [imageMass, rel]
    simpa [imageMass,R] using hm
  have rate {E : Type} [NormedAddCommGroup E] [NormedSpace ℝ E] {f : Event → E}
      (df : Differentiable ℝ f) (y : Space) :
      fderiv ℝ (f ∘ R) (0,y) (1,0) = fderiv ℝ f (τ,y) (1,0) := by
    have dr : HasFDerivAt R (ContinuousLinearMap.id ℝ Event) (0,y) :=
      (hasFDerivAt_id (𝕜 := ℝ) ((0:ℝ),y)).const_add (τ,(0:Space))
    rw [((df (R (0,y))).hasFDerivAt.comp (0,y) dr).fderiv, base]
    rfl
  have result := materialContinuity (h.comp hR) (c.comp (hR.of_le (by norm_num)))
    beginFlow law x
  have hvel : velocity (φ ∘ R) = fun y => fderiv ℝ φ (τ,y) (1,0) :=
    funext (rate (h.differentiable (by norm_num)))
  rw [rate (c.differentiable one_ne_zero),hvel] at result
  simpa only [Function.comp_apply,base] using result

/-! ### Uniform expansion

With time in fixed units the linear scale is exp(t) and the density is exp(−3t).
The two terms in the continuity equation are individually nonzero.
-/

def expansion (z : Event) : Space := Real.exp z.1 • z.2

def thinning (z : Event) : ℝ := Real.exp (-3 * z.1)

theorem expansionSmooth : ContDiff ℝ 2 expansion := by
  unfold expansion
  fun_prop

theorem thinningSmooth : ContDiff ℝ 1 thinning := by
  unfold thinning
  fun_prop

theorem expansionStart : slice expansion 0 = id := by
  funext x
  simp [slice, expansion]

theorem expansionScale (s : ℝ) (x : Space) :
    (grad (slice expansion s) x).det = Real.exp (3 * s) := by
  have he : grad (slice expansion s) x = Real.exp s • (1 : Mat) := by
    have hd := (hasFDerivAt_id (𝕜 := ℝ) x).const_smul (Real.exp s)
    ext i j
    change fderiv ℝ (Real.exp s • (id : Space → Space)) x (Pi.single j 1) i = _
    rw [hd.fderiv]
    change Real.exp s * ((Pi.single j 1 : Space) i) = _
    simp [Pi.single_apply, Matrix.one_apply]
  rw [he, Matrix.det_smul, Matrix.det_one, mul_one]
  simp [show (3 : ℝ) * s = s + s + s by ring, Real.exp_add]
  ring

theorem expandingMass : Conserves thinning expansion := by
  intro p r _
  refine (pullbackNear thinning expansionSmooth expansionStart (regionCompact p r)).trans ?_
  exact Eventually.of_forall fun s => by
    simp only [transported, thinning, expansionScale, ← Real.exp_add, neg_mul,
      neg_add_cancel, mul_zero]

theorem expandingBalance (x : Space) :
    fderiv ℝ thinning (0,x) (1,0) = -3 ∧
      div (fun z => thinning (0,z) • velocity expansion z) x = 3 := by
  have hc := materialContinuity expansionSmooth thinningSmooth expansionStart expandingMass x
  have hd : HasDerivAt (fun t => thinning (t,x)) (-3) 0 := by
    simpa [thinning] using (((hasDerivAt_id' (0 : ℝ)).const_mul (-3)).exp)
  have hr := (timeRate thinningSmooth 0 x).unique hd
  exact ⟨hr, by linarith⟩

def unweighted (ρ : Event → ℝ) (φ : Event → Space) (K : Set Space) (s : ℝ) : ℝ :=
  ∫ x in K, ρ (s,slice φ s x)

/-- Dropping the volume factor produces spurious conservation for unit density
and a uniformly expanding body. The actual flux divergence is three. -/
theorem missingJacobian :
    (∀ p r, 0 < r → unweighted (fun _ => 1) expansion (region p r) =ᶠ[𝓝 0]
      (fun _ => ∫ _ in region p r, (1 : ℝ))) ∧
    ¬ Conserves (fun _ => 1) expansion := by
  refine ⟨fun _ _ _ => Eventually.of_forall fun _ => rfl, fun mass => ?_⟩
  have h := materialContinuity expansionSmooth contDiff_const expansionStart mass 0
  have good := (expandingBalance 0).2
  simp only [thinning, mul_zero, Real.exp_zero, one_smul] at good
  have h0 := (timeRate (f := fun _ => (1 : ℝ)) contDiff_const 0 0).unique
    (hasDerivAt_const (0 : ℝ) 1)
  rw [h0, zero_add] at h
  simp only [one_smul] at h
  exact (by norm_num : (3 : ℝ) ≠ 0) (good.symm.trans h)

end
end NyeStack.Continuum
```
