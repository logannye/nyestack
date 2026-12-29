# First variation of surface area

Compact chart pieces of regular surfaces in Euclidean three-space. For the global statement, supply a compatible finite cover, continuous partition weights and smooth transitions. Normal and velocity fields must extend as specified. The mean curvature is minus half the trace of the normal differential. The cover and its identification with a physical surface are inputs.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.LinearAlgebra.Matrix.NonsingularInverse
import Mathlib.LinearAlgebra.Matrix.Trace
import Mathlib.MeasureTheory.Function.Jacobian
import Mathlib.LinearAlgebra.Basis.Fin
import Mathlib.Analysis.SpecialFunctions.Pow.Deriv
import Mathlib.MeasureTheory.Measure.OpenPos
import Mathlib.Analysis.Calculus.ParametricIntegral
import Mathlib.Analysis.Calculus.FDeriv.Symmetric
import Mathlib.Analysis.Calculus.Deriv.Prod
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.InnerProductSpace.Calculus
import Mathlib.Analysis.InnerProductSpace.PiL2
import Mathlib.Analysis.SpecialFunctions.Sqrt
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Deriv
import Mathlib.MeasureTheory.Measure.Lebesgue.Basic
import Mathlib.Tactic.FunProp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.NormNum

namespace NyeStack.AreaVariation
open MeasureTheory Set Filter Metric
open scoped Topology RealInnerProductSpace
noncomputable section

abbrev Plane := ℝ × ℝ

/-- A pointwise neighborhood of each point on a compact slice gives one
    compact time interval on which the integrand has a bounded derivative. -/
theorem vary {K : Set Plane} (hK : IsCompact K) {w : Plane → ℝ}
    (cw : ContinuousOn w K) {f g : ℝ × Plane → ℝ}
    (localRule : ∀ x ∈ K, ∀ᶠ z in 𝓝 ((0:ℝ),x),
      ContinuousAt f z ∧ ContinuousAt g z ∧
        HasDerivAt (fun t => f (t,z.2)) (g z) z.1) :
    HasDerivAt (fun t => ∫ x in K, w x * f (t,x)) (∫ x in K, w x * g (0,x)) 0 := by
  let good := {z : ℝ × Plane | ContinuousAt f z ∧ ContinuousAt g z ∧
    HasDerivAt (fun t => f (t,z.2)) (g z) z.1}
  have cover : {(0:ℝ)} ×ˢ K ⊆ interior good := by
    rintro ⟨t,x⟩ ⟨ht,hx⟩
    change t = 0 at ht
    subst t
    exact mem_interior_iff_mem_nhds.mpr (localRule x hx)
  obtain ⟨T,U,oT,_,zero,sub,ok⟩ :=
    generalized_tube_lemma isCompact_singleton hK isOpen_interior cover
  obtain ⟨r,hr,inc⟩ := nhds_basis_closedBall.mem_iff.mp (oT.mem_nhds (zero rfl))
  let I := closedBall (0:ℝ) r
  have on (t) (ht : t ∈ I) (x) (hx : x ∈ K) : (t,x) ∈ good :=
    interior_subset (ok ⟨inc ht,sub hx⟩)
  have cont (t) (ht : t ∈ I) : ContinuousOn (fun x => f (t,x)) K :=
    fun x hx => ((on t ht x hx).1.comp
      (continuousAt_const.prodMk_nhds continuousAt_id)).continuousWithinAt
  have mem : (0:ℝ) ∈ I := mem_closedBall_self hr.le
  have init : ContinuousOn (fun x => g (0,x)) K :=
    fun x hx => ((on 0 mem x hx).2.1.comp
      (continuousAt_const.prodMk_nhds continuousAt_id)).continuousWithinAt
  have cg : ContinuousOn g (I ×ˢ K) :=
    fun z hz => (on _ hz.1 _ hz.2).2.1.continuousWithinAt
  have wprod : ContinuousOn (fun z : ℝ × Plane => w z.2) (I ×ˢ K) :=
    cw.comp continuousOn_snd (fun _ hz => hz.2)
  obtain ⟨B,hB⟩ := ((isCompact_closedBall _ _).prod hK).exists_bound_of_continuousOn
    (wprod.mul cg)
  have b : IntegrableOn (fun _ : Plane => B) K := continuousOn_const.integrableOn_compact hK
  have near : I ∈ 𝓝 (0:ℝ) := closedBall_mem_nhds _ hr
  exact (hasDerivAt_integral_of_dominated_loc_of_deriv_le
    (F := fun t x => w x * f (t,x)) (F' := fun t x => w x * g (t,x)) near
    ((eventually_mem_set.mpr near).mono fun t ht =>
      (cw.mul (cont t ht)).aestronglyMeasurable hK.measurableSet)
    ((cw.mul (cont 0 mem)).integrableOn_compact hK)
    ((cw.mul init).aestronglyMeasurable hK.measurableSet)
    ((ae_restrict_mem hK.measurableSet).mono fun x hx t ht => hB (t,x) ⟨ht,hx⟩)
    b ((ae_restrict_mem hK.measurableSet).mono fun x hx t ht =>
      (on t ht x hx).2.2.const_mul (w x))).2

variable {E : Type*} [NormedAddCommGroup E] [InnerProductSpace ℝ E]

def gram (u v : E) := ⟪u,u⟫ * ⟪v,v⟫ - ⟪u,v⟫ ^ 2

/-- Half the derivative of the Gram determinant, including the mixed term. -/
def cofactor (u v a b : E) :=
  ⟪a,u⟫ * ⟪v,v⟫ + ⟪b,v⟫ * ⟪u,u⟫ - (⟪a,v⟫ + ⟪b,u⟫) * ⟪u,v⟫

theorem gramDeriv {u v : ℝ → E} {a b : E} {s : ℝ}
    (du : HasDerivAt u a s) (dv : HasDerivAt v b s) :
    HasDerivAt (fun t => gram (u t) (v t)) (2 * cofactor (u s) (v s) a b) s := by
  have h := ((du.inner ℝ du).mul (dv.inner ℝ dv)).sub ((du.inner ℝ dv).pow 2)
  convert h using 1 <;> try rfl
  simp only [cofactor, real_inner_comm a (u s), real_inner_comm b (v s),
    real_inner_comm b (u s)]
  ring

theorem densityDeriv {u v : ℝ → E} {a b : E} {s : ℝ}
    (du : HasDerivAt u a s) (dv : HasDerivAt v b s) (pos : 0 < gram (u s) (v s)) :
    HasDerivAt (fun t => √(gram (u t) (v t)))
      (cofactor (u s) (v s) a b / √(gram (u s) (v s))) s := by
  convert (gramDeriv du dv).sqrt pos.ne' using 1
  rw [mul_div_mul_left _ _ (two_ne_zero' ℝ)]

def basisU : Plane := (1,0)
def basisV : Plane := (0,1)

def tangent (Y : Plane → E) (x e : Plane) := fderiv ℝ Y x e

def density (Y : Plane → E) (x : Plane) :=
  √(gram (tangent Y x basisU) (tangent Y x basisV))

/-- Parametric area counts sheets with multiplicity. -/
def area (K : Set Plane) (Y : Plane → E) := ∫ x in K, density Y x

/-- Signed mean curvature in the unit normal direction N, with shape
    operator −dN projected to the tangent space. H is half the trace. -/
def mean (Y N : Plane → E) (x : Plane) :=
  let u := tangent Y x basisU
  let v := tangent Y x basisV
  (-cofactor u v (tangent N x basisU) (tangent N x basisV)) / (2 * gram u v)

def slice (X : ℝ × Plane → E) (t : ℝ) (x : Plane) := X (t,x)

def axis (X : ℝ × Plane → E) (e : Plane) (z : ℝ × Plane) :=
  fderiv ℝ X z (0,e)

def mixed (X : ℝ × Plane → E) (e : Plane) (z : ℝ × Plane) :=
  fderiv ℝ (fderiv ℝ X) z (1,0) (0,e)

def velocity (X : ℝ × Plane → E) (x : Plane) :=
  fderiv ℝ X (0,x) (1,0)

variable {X : ℝ × Plane → E} {z : ℝ × Plane} {x : Plane}

theorem sliceTangent (d : DifferentiableAt ℝ X z) (e : Plane) :
    tangent (slice X z.1) z.2 e = axis X e z := by
  have embed := (hasFDerivAt_const (𝕜 := ℝ) z.1 z.2).prodMk
    (hasFDerivAt_id (𝕜 := ℝ) z.2)
  have h := d.hasFDerivAt.comp z.2 embed
  change HasFDerivAt (slice X z.1) _ z.2 at h
  rw [tangent,h.fderiv]
  rfl

theorem axisDeriv (smooth : ContDiffAt ℝ 2 X z) (e : Plane) :
    HasDerivAt (fun t => axis X e (t,z.2)) (mixed X e z) z.1 := by
  have h : ContDiffAt ℝ 1 (fderiv ℝ X) z := smooth.fderiv_right le_rfl
  have d := (h.differentiableAt one_ne_zero).hasFDerivAt.comp_hasDerivAt z.1
    ((hasDerivAt_id' z.1).prodMk (hasDerivAt_const z.1 z.2))
  simpa only [axis,mixed,Function.comp_apply,map_zero,add_zero] using
    d.clm_apply (hasDerivAt_const z.1 ((0:ℝ),e))

theorem velocityDeriv (smooth : ContDiffAt ℝ 2 X (0,x)) (e : Plane) :
    mixed X e (0,x) = tangent (velocity X) x e := by
  have h : ContDiffAt ℝ 1 (fderiv ℝ X) (0,x) := smooth.fderiv_right le_rfl
  have embed := (hasFDerivAt_const (𝕜 := ℝ) (0:ℝ) x).prodMk
    (hasFDerivAt_id (𝕜 := ℝ) x)
  have d := ((h.differentiableAt one_ne_zero).hasFDerivAt.comp x embed).clm_apply
    (hasFDerivAt_const (𝕜 := ℝ) ((1:ℝ),(0:Plane)) x)
  change HasFDerivAt (velocity X) _ x at d
  rw [tangent,d.fderiv,mixed,(smooth.isSymmSndFDerivAt (by simp)).eq]
  simp

def rate (X : ℝ × Plane → E) (z : ℝ × Plane) :=
  cofactor (axis X basisU z) (axis X basisV z)
    (mixed X basisU z) (mixed X basisV z) /
    √(gram (axis X basisU z) (axis X basisV z))

theorem localDensity (smooth : ContDiffAt ℝ 2 X z)
    (regular : 0 < gram (axis X basisU z) (axis X basisV z)) :
    ContinuousAt (fun p : ℝ × Plane => density (slice X p.1) p.2) z ∧
    ContinuousAt (rate X) z ∧
    HasDerivAt (fun t => density (slice X t) z.2) (rate X z) z.1 := by
  have h : ContDiffAt ℝ 1 (fderiv ℝ X) z := smooth.fderiv_right le_rfl
  have cm (e) : ContinuousAt (mixed X e) z :=
    (((h.fderiv_right (m := 0) (by simp)).continuousAt.clm_apply
      continuousAt_const).clm_apply continuousAt_const)
  have ca (e) : ContinuousAt (axis X e) z := h.continuousAt.clm_apply continuousAt_const
  have cu := ca basisU
  have cv := ca basisV
  have cg : ContinuousAt (fun p => gram (axis X basisU p) (axis X basisV p)) z :=
    ((cu.inner cu).mul (cv.inner cv)).sub ((cu.inner cv).pow 2)
  have eqn : (fun p : ℝ × Plane => density (slice X p.1) p.2) =ᶠ[𝓝 z]
      fun p => √(gram (axis X basisU p) (axis X basisV p)) := by
    filter_upwards [smooth.eventually (by simp)] with p hp
    simp only [density,sliceTangent (hp.differentiableAt two_ne_zero)]
  refine ⟨cg.sqrt.congr eqn.symm,?_,?_⟩
  · have a := cm basisU
    have b := cm basisV
    exact ((((a.inner cu).mul (cv.inner cv)).add ((b.inner cv).mul (cu.inner cu))).sub
      (((a.inner cv).add (b.inner cu)).mul (cu.inner cv))).div cg.sqrt
      (Real.sqrt_ne_zero'.mpr regular)
  · apply (densityDeriv (axisDeriv smooth basisU) (axisDeriv smooth basisV) regular
      ).congr_of_eventuallyEq
    have along : Tendsto (fun t : ℝ => (t,z.2)) (𝓝 z.1) (𝓝 z) :=
      continuousAt_id.prodMk_nhds continuousAt_const
    filter_upwards [along.eventually (smooth.eventually (by simp))] with t ht
    change ContDiffAt ℝ 2 X (t,z.2) at ht
    have h (e) : tangent (slice X t) z.2 e = axis X e (t,z.2) :=
      sliceTangent (ht.differentiableAt two_ne_zero) e
    rw [density,h,h]

def regular (Y : Plane → E) (x : Plane) :=
  0 < gram (tangent Y x basisU) (tangent Y x basisV)

def unitNormal (Y N : Plane → E) (x : Plane) :=
  ⟪N x,N x⟫ = 1 ∧ ⟪N x,tangent Y x basisU⟫ = 0 ∧ ⟪N x,tangent Y x basisV⟫ = 0

variable {K : Set Plane} {N : Plane → E} {η : Plane → ℝ}

theorem rateFormula (hK : IsCompact K) {w : Plane → ℝ} (cw : ContinuousOn w K)
    (smooth : ∀ x ∈ K, ContDiffAt ℝ 2 X (0,x))
    (imm : ∀ x ∈ K, regular (slice X 0) x) :
    HasDerivAt (fun t => ∫ x in K, w x * density (slice X t) x)
      (∫ x in K, w x * rate X (0,x)) 0 := by
  apply vary (f := fun z => density (slice X z.1) z.2) hK cw
  intro x hx
  have h := smooth x hx
  have c (e) : ContinuousAt (axis X e) (0,x) :=
    (h.fderiv_right (m := 1) le_rfl).continuousAt.clm_apply continuousAt_const
  have cu := c basisU
  have cv := c basisV
  have cg : ContinuousAt (fun p => gram (axis X basisU p) (axis X basisV p)) (0,x) :=
    ((cu.inner cu).mul (cv.inner cv)).sub ((cu.inner cv).pow 2)
  have g : 0 < gram (axis X basisU (0,x)) (axis X basisV (0,x)) := by
    rw [← sliceTangent (h.differentiableAt two_ne_zero),
      ← sliceTangent (h.differentiableAt two_ne_zero)]
    exact imm x hx
  filter_upwards [h.eventually (by simp),cg (Ioi_mem_nhds g)] with z hs hg
  exact localDensity hs hg

theorem normalCofactor (u v n a b : E) (p q r : ℝ)
    (hu : ⟪n,u⟫ = 0) (hv : ⟪n,v⟫ = 0) :
    cofactor u v (r • a + p • n) (r • b + q • n) = r * cofactor u v a b := by
  simp only [cofactor,inner_add_left,real_inner_smul_left,hu,hv]
  ring

theorem normalize {d : ℝ} (hd : 0 < d) (r a : ℝ) :
    r * a / √d = -2 * r * ((-a) / (2 * d)) * √d := by
  field_simp [Real.sqrt_ne_zero'.mpr hd,hd.ne']
  rw [Real.sq_sqrt hd.le]

theorem normalRate (smooth : ContDiffAt ℝ 2 X (0,x))
    (imm : regular (slice X 0) x)
    (normal : unitNormal (slice X 0) N x)
    (dN : DifferentiableAt ℝ N x) (dη : DifferentiableAt ℝ η x)
    (h : velocity X =ᶠ[𝓝 x] fun y => η y • N y) :
    rate X (0,x) = -2 * η x * mean (slice X 0) N x * density (slice X 0) x := by
  have dh (e) : mixed X e (0,x) =
      η x • tangent N x e + (fderiv ℝ η x e) • N x := by
    rw [velocityDeriv smooth,tangent,h.fderiv_eq,fderiv_fun_smul dη dN]
    rfl
  have ds (e) : axis X e (0,x) = tangent (slice X 0) x e :=
    (sliceTangent (smooth.differentiableAt two_ne_zero) e).symm
  rw [rate,dh,dh,ds,ds,normalCofactor _ _ _ _ _ _ _ _ normal.2.1 normal.2.2]
  exact normalize imm _ _

theorem velocityEq {v : E} (smooth : ContDiffAt ℝ 2 X (0,x))
    (d : HasDerivAt (fun t => X (t,x)) v 0) : velocity X x = v := by
  have h := (smooth.differentiableAt two_ne_zero).hasFDerivAt.comp_hasDerivAt (0:ℝ)
    ((hasDerivAt_id' (0:ℝ)).prodMk (hasDerivAt_const (0:ℝ) x))
  exact h.unique d

/-- First variation on a compact parameter set under a normal initial
    velocity specified on a neighborhood. The area element is Lebesgue
    measure weighted by the square root of the Gram determinant. -/
theorem weightedNormalVariation (hK : IsCompact K) {w : Plane → ℝ} (cw : ContinuousOn w K)
    (smooth : ∀ x ∈ K, ContDiffAt ℝ 2 X (0,x))
    (imm : ∀ x ∈ K, regular (slice X 0) x)
    (normal : ∀ x ∈ K, unitNormal (slice X 0) N x)
    (dN : ∀ x ∈ K, DifferentiableAt ℝ N x) (dη : ∀ x ∈ K, DifferentiableAt ℝ η x)
    (d : ∀ x ∈ K, ∀ᶠ y in 𝓝 x, HasDerivAt (fun t => X (t,y)) (η y • N y) 0) :
    HasDerivAt (fun t => ∫ x in K, w x * density (slice X t) x)
      (∫ x in K, w x * (-2 * η x * mean (slice X 0) N x * density (slice X 0) x)) 0 := by
  have eqn : (∫ x in K, w x * rate X (0,x)) =
      ∫ x in K, w x * (-2 * η x * mean (slice X 0) N x * density (slice X 0) x) := by
    apply setIntegral_congr_fun hK.measurableSet
    intro x hx
    apply congrArg (w x * ·)
    apply normalRate (smooth x hx) (imm x hx) (normal x hx) (dN x hx) (dη x hx)
    have embed : Tendsto (fun y : Plane => ((0:ℝ),y)) (𝓝 x) (𝓝 ((0:ℝ),x)) :=
      continuousAt_const.prodMk_nhds continuousAt_id
    filter_upwards [embed.eventually ((smooth x hx).eventually (by simp)),d x hx] with y hy dy
    exact velocityEq hy dy
  rw [← eqn]
  exact rateFormula hK cw smooth imm

theorem normalVariation (hK : IsCompact K) (smooth : ∀ x ∈ K, ContDiffAt ℝ 2 X (0,x))
    (imm : ∀ x ∈ K, regular (slice X 0) x)
    (normal : ∀ x ∈ K, unitNormal (slice X 0) N x)
    (dN : ∀ x ∈ K, DifferentiableAt ℝ N x) (dη : ∀ x ∈ K, DifferentiableAt ℝ η x)
    (d : ∀ x ∈ K, ∀ᶠ y in 𝓝 x, HasDerivAt (fun t => X (t,y)) (η y • N y) 0) :
    HasDerivAt (fun t => area K (slice X t))
      (∫ x in K, -2 * η x * mean (slice X 0) N x * density (slice X 0) x) 0 := by
  simpa only [area,one_mul] using weightedNormalVariation hK
    (w := fun _ => 1) continuousOn_const smooth imm normal dN dη d

/-- Interior normal speed with support away from the boundary. At each
    frontier point, for all nearby parameter points, the family is fixed
    for all sufficiently small times. No boundary regularity is used. -/
theorem firstVariation (hK : IsCompact K) (smooth : ∀ x ∈ K, ContDiffAt ℝ 2 X (0,x))
    (imm : ∀ x ∈ K, regular (slice X 0) x)
    (normal : ∀ x ∈ K, unitNormal (slice X 0) N x)
    (dN : ∀ x ∈ K, DifferentiableAt ℝ N x) (dη : ∀ x ∈ K, DifferentiableAt ℝ η x)
    (support : tsupport η ⊆ interior K)
    (fixed : ∀ x ∈ frontier K, ∀ᶠ y in 𝓝 x, ∀ᶠ t in 𝓝 (0:ℝ), X (t,y) = X (0,y))
    (d : ∀ x ∈ interior K, HasDerivAt (fun t => X (t,x)) (η x • N x) 0) :
    HasDerivAt (fun t => area K (slice X t))
      (∫ x in K, -2 * η x * mean (slice X 0) N x * density (slice X 0) x) 0 := by
  apply normalVariation hK smooth imm normal dN dη
  intro x hx
  by_cases hi : x ∈ interior K
  · exact (eventually_mem_set.mpr (isOpen_interior.mem_nhds hi)).mono d
  · have hb : x ∈ frontier K := ⟨subset_closure hx,hi⟩
    have vanish := notMem_tsupport_iff_eventuallyEq.mp (mt (@support x) hi)
    filter_upwards [vanish,fixed x hb] with y hy fy
    change η y = 0 at hy
    rw [hy,zero_smul]
    exact (hasDerivAt_const (0:ℝ) (X (0,y))).congr_of_eventuallyEq fy

def firstForm (Y : Plane → E) (x : Plane) : Matrix (Fin 2) (Fin 2) ℝ :=
  let u := tangent Y x basisU
  let v := tangent Y x basisV
  !![⟪u,u⟫, ⟪u,v⟫; ⟪v,u⟫, ⟪v,v⟫]

def secondForm (Y N : Plane → E) (x : Plane) : Matrix (Fin 2) (Fin 2) ℝ :=
  let u := tangent Y x basisU
  let v := tangent Y x basisV
  let a := tangent N x basisU
  let b := tangent N x basisV
  !![-⟪a,u⟫, -⟪b,u⟫; -⟪a,v⟫, -⟪b,v⟫]

/-- Differentiating normality identifies each second form entry with
    the corresponding normal component of the second derivative. -/
theorem weingarten {Y : Plane → E} (smooth : ContDiffAt ℝ 2 Y x)
    (dN : DifferentiableAt ℝ N x) (u v : Plane)
    (orth : (fun y => ⟪N y,tangent Y y u⟫) =ᶠ[𝓝 x] fun _ => 0) :
    -⟪tangent N x v,tangent Y x u⟫ = ⟪N x,fderiv ℝ (fderiv ℝ Y) x v u⟫ := by
  have d := (smooth.fderiv_right (m := 1) le_rfl).differentiableAt one_ne_zero
  have eqn := fderiv_inner_apply ℝ dN (d.clm_apply (differentiableAt_const u)) v
  change fderiv ℝ (fun y => ⟪N y,tangent Y y u⟫) x v = _ at eqn
  rw [orth.fderiv_eq,fderiv_clm_apply d (differentiableAt_const u)] at eqn
  simp at eqn
  unfold tangent
  linarith

theorem metricDet (Y : Plane → E) (x : Plane) :
    (firstForm Y x).det = gram (tangent Y x basisU) (tangent Y x basisV) := by
  simp only [firstForm,Matrix.det_fin_two_of,gram,real_inner_comm (tangent Y x basisU)
    (tangent Y x basisV),sq]

/-- On a regular patch the metric is invertible and raising the first
    index of the second form gives the signed shape operator. -/
theorem shapeTrace {Y : Plane → E} (N : Plane → E) (h : regular Y x) :
    let g := firstForm Y x
    let b := secondForm Y N x
    0 < g.det ∧ g * (g⁻¹ * b) = b ∧ mean Y N x = (g⁻¹ * b).trace / 2 := by
  have pos : 0 < (firstForm Y x).det := (metricDet Y x).symm ▸ h
  refine ⟨pos,Matrix.mul_nonsing_inv_cancel_left _ _ (isUnit_iff_ne_zero.mpr pos.ne'),?_⟩
  rw [Matrix.inv_def,Ring.inverse_eq_inv,metricDet,Matrix.trace_fin_two]
  simp only [Matrix.mul_apply,Fin.sum_univ_two,Matrix.smul_apply,smul_eq_mul,
    firstForm,secondForm,Matrix.adjugate_fin_two_of,Matrix.of_apply,Matrix.cons_val_zero,
    Matrix.cons_val_one,mean,cofactor,
    real_inner_comm (tangent Y x basisU) (tangent Y x basisV)]
  ring

theorem planeDet (T : Plane →L[ℝ] Plane) :
    T.det = (T basisU).1 * (T basisV).2 - (T basisV).1 * (T basisU).2 := by
  change LinearMap.det T.toLinearMap = _
  rw [← LinearMap.det_toMatrix (Module.Basis.finTwoProd ℝ),Matrix.det_fin_two]
  simp [LinearMap.toMatrix_apply,basisU,basisV]

theorem gramChange (u v : E) (a b c d : ℝ) :
    gram (a • u + c • v) (b • u + d • v) = (a*d - b*c)^2 * gram u v := by
  simp only [gram,inner_add_left,inner_add_right,real_inner_smul_left,
    real_inner_smul_right,real_inner_comm u v]
  ring

theorem cofactorChange (u v p q : E) (a b c d : ℝ) :
    cofactor (a • u + c • v) (b • u + d • v) (a • p + c • q) (b • p + d • q) =
      (a*d - b*c)^2 * cofactor u v p q := by
  simp only [cofactor,inner_add_left,inner_add_right,real_inner_smul_left,
    real_inner_smul_right,real_inner_comm u v]
  ring

variable {Y Z : Plane → E} {τ : Plane → Plane}

theorem tangentChange (dτ : DifferentiableAt ℝ τ x) (dY : DifferentiableAt ℝ Y (τ x))
    (eqn : Z =ᶠ[𝓝 x] Y ∘ τ) (e : Plane) :
    tangent Z x e = (fderiv ℝ τ x e).1 • tangent Y (τ x) basisU +
      (fderiv ℝ τ x e).2 • tangent Y (τ x) basisV := by
  have split (p : Plane) : fderiv ℝ Y (τ x) p =
      p.1 • tangent Y (τ x) basisU + p.2 • tangent Y (τ x) basisV := by
    rw [tangent,tangent,← map_smul,← map_smul,← map_add]
    congr 1
    ext <;> simp [basisU,basisV]
  rw [tangent,eqn.fderiv_eq,fderiv_comp x dY dτ,ContinuousLinearMap.comp_apply,split]

theorem gramTransition (dτ : DifferentiableAt ℝ τ x) (dY : DifferentiableAt ℝ Y (τ x))
    (eqn : Z =ᶠ[𝓝 x] Y ∘ τ) :
    gram (tangent Z x basisU) (tangent Z x basisV) =
      (fderiv ℝ τ x).det ^ 2 * gram (tangent Y (τ x) basisU) (tangent Y (τ x) basisV) := by
  rw [tangentChange dτ dY eqn,tangentChange dτ dY eqn,gramChange,planeDet]

theorem densityChange (dτ : DifferentiableAt ℝ τ x) (dY : DifferentiableAt ℝ Y (τ x))
    (eqn : Z =ᶠ[𝓝 x] Y ∘ τ) :
    density Z x = |(fderiv ℝ τ x).det| * density Y (τ x) := by
  rw [density,density,gramTransition dτ dY eqn,Real.sqrt_mul (sq_nonneg _),Real.sqrt_sq_eq_abs]

theorem meanChange {M : Plane → E} (dτ : DifferentiableAt ℝ τ x)
    (det : (fderiv ℝ τ x).det ≠ 0)
    (dY : DifferentiableAt ℝ Y (τ x)) (dN : DifferentiableAt ℝ N (τ x))
    (eqn : Z =ᶠ[𝓝 x] Y ∘ τ) (eqN : M =ᶠ[𝓝 x] N ∘ τ) :
    mean Z M x = mean Y N (τ x) := by
  unfold mean
  dsimp only
  rw [gramTransition dτ dY eqn,tangentChange dτ dY eqn,tangentChange dτ dY eqn,
    tangentChange dτ dN eqN,tangentChange dτ dN eqN,cofactorChange,← planeDet,
    ← mul_neg,mul_left_comm (2:ℝ),mul_div_mul_left _ _ (pow_ne_zero 2 det)]

theorem planeHaar : (volume : Measure Plane).IsAddHaarMeasure := by
  change Measure.IsAddHaarMeasure ((volume : Measure ℝ).prod (volume : Measure ℝ))
  infer_instance

theorem areaChange (hK : MeasurableSet K) (inj : InjOn τ K)
    (dτ : ∀ x ∈ K, DifferentiableAt ℝ τ x)
    (dY : ∀ x ∈ K, DifferentiableAt ℝ Y (τ x)) :
    area K (Y ∘ τ) = area (τ '' K) Y := by
  let hHaar := planeHaar
  rw [area,area,integral_image_eq_integral_abs_det_fderiv_smul volume hK
    (f' := fderiv ℝ τ) (fun x hx => (dτ x hx).hasFDerivAt.hasFDerivWithinAt) inj]
  exact setIntegral_congr_fun hK fun x hx =>
    densityChange (dτ x hx) (dY x hx) EventuallyEq.rfl

/-- Closed parameter pieces of charts. The label space S can contain an
    extension of the surface beyond a physical boundary. -/
structure Patch (S : Type*) where
  dom : Set Plane
  compact : IsCompact dom
  chart : Plane → S
  inj : InjOn chart dom

variable {S : Type*} {P Q : Patch S}

def Patch.overlap (P Q : Patch S) := P.dom ∩ P.chart ⁻¹' (Q.chart '' Q.dom)

/-- On the overlap the coordinate map extends differentiably, even at
    edges. Requiring equality of germs prevents differentiating an
    identity known only on a closed piece of empty interior. -/
structure Transition (P Q : Patch S) where
  map : Plane → Plane
  measurable : MeasurableSet (P.overlap Q)
  into : MapsTo map (P.overlap Q) Q.dom
  germ : ∀ x ∈ P.overlap Q, P.chart =ᶠ[𝓝 x] Q.chart ∘ map
  diff : ∀ x ∈ P.overlap Q, DifferentiableAt ℝ map x
  det : ∀ x ∈ P.overlap Q, (fderiv ℝ map x).det ≠ 0

theorem Transition.bijection (t : Transition P Q) :
    BijOn t.map (P.overlap Q) (Q.overlap P) := by
  have eqn (x) (hx : x ∈ P.overlap Q) : P.chart x = Q.chart (t.map x) :=
    (t.germ x hx).eq_of_nhds
  refine ⟨fun x hx => ⟨t.into hx, x,hx.1,eqn x hx⟩,?_,?_⟩
  · intro x hx y hy h
    apply P.inj hx.1 hy.1
    rw [eqn x hx,eqn y hy,h]
  · rintro y ⟨hy,x,hx,h⟩
    have hx' : x ∈ P.overlap Q := ⟨hx,y,hy,h.symm⟩
    exact ⟨x,hx',Q.inj (t.into hx') hy ((eqn x hx').symm.trans h)⟩

def Patch.pull (P : Patch S) (Y : S → E) (g : S → ℝ) :=
  ∫ x in P.dom, g (P.chart x) * density (Y ∘ P.chart) x

theorem Patch.restrict (P Q : Patch S) (Y : S → E) (g : S → ℝ)
    (h : ∀ s ∉ Q.chart '' Q.dom, g s = 0) :
    P.pull Y g = ∫ x in P.overlap Q, g (P.chart x) * density (Y ∘ P.chart) x := by
  unfold pull overlap
  apply setIntegral_eq_of_subset_of_forall_sdiff_eq_zero P.compact.measurableSet
    (inter_subset_left)
  intro x hx
  rw [h _ (fun ex => hx.2 ⟨hx.1,ex⟩),zero_mul]

theorem Transition.transfer (t : Transition P Q) {Y : S → E} (g : S → ℝ)
    (p : ∀ s ∉ P.chart '' P.dom, g s = 0) (q : ∀ s ∉ Q.chart '' Q.dom, g s = 0)
    (d : ∀ x ∈ Q.dom, DifferentiableAt ℝ (Y ∘ Q.chart) x) :
    P.pull Y g = Q.pull Y g := by
  let hHaar := planeHaar
  rw [P.restrict Q Y g q,Q.restrict P Y g p,← t.bijection.image_eq,
    integral_image_eq_integral_abs_det_fderiv_smul volume t.measurable
      (f' := fderiv ℝ t.map) (fun x hx => (t.diff x hx).hasFDerivAt.hasFDerivWithinAt)
      t.bijection.injOn]
  apply setIntegral_congr_fun t.measurable
  intro x hx
  have eqn : Y ∘ P.chart =ᶠ[𝓝 x] (Y ∘ Q.chart) ∘ t.map :=
    (t.germ x hx).mono fun y hy => congrArg Y hy
  have base : P.chart x = Q.chart (t.map x) := (t.germ x hx).eq_of_nhds
  simp only [base,densityChange (t.diff x hx) (d _ (t.into hx)) eqn,smul_eq_mul]
  ring

variable {ι κ : Type*} [Fintype ι] [Fintype κ] {T : Set S}

/-- T is the represented surface. A partition of unity is evaluated on
    material points, independently of time. -/
structure Cover (T : Set S) (ι : Type*) [Fintype ι] where
  piece : ι → Patch S
  into : ∀ i, MapsTo (piece i).chart (piece i).dom T
  change : ∀ i j, Transition (piece i) (piece j)
  weight : ι → S → ℝ
  nonneg : ∀ i s, 0 ≤ weight i s
  support : ∀ i s, s ∉ (piece i).chart '' (piece i).dom → weight i s = 0
  total : ∀ s ∈ T, ∑ i, weight i s = 1
  cont : ∀ i, ContinuousOn (weight i ∘ (piece i).chart) (piece i).dom

def Cover.integrate (A : Cover T ι) (Y : S → E) (f : S → ℝ) :=
  ∑ i, (A.piece i).pull Y (A.weight i * f)

theorem densityContinuous {Y : Plane → E} (smooth : ContDiffAt ℝ 1 Y x) :
    ContinuousAt (density Y) x := by
  have d (e) : ContinuousAt (fun y => tangent Y y e) x :=
    (smooth.fderiv_right (m := 0) (by simp)).continuousAt.clm_apply continuousAt_const
  have u := d basisU
  have v := d basisV
  exact (((u.inner u).mul (v.inner v)).sub ((u.inner v).pow 2)).sqrt

theorem Patch.split (P : Patch S) (B : Cover T κ) (Y : S → E) (g : S → ℝ)
    (into : MapsTo P.chart P.dom T)
    (cg : ContinuousOn (g ∘ P.chart) P.dom)
    (cb : ∀ j, ContinuousOn (B.weight j ∘ P.chart) P.dom)
    (smooth : ∀ x ∈ P.dom, ContDiffAt ℝ 1 (Y ∘ P.chart) x) :
    P.pull Y g = ∑ j, P.pull Y (g * B.weight j) := by
  have cd : ContinuousOn (density (Y ∘ P.chart)) P.dom :=
    fun x hx => (densityContinuous (smooth x hx)).continuousWithinAt
  unfold pull
  rw [← integral_finsetSum]
  · apply setIntegral_congr_fun P.compact.measurableSet
    intro x hx
    simp only [Pi.mul_apply,← Finset.sum_mul,← Finset.mul_sum,B.total _ (into hx),mul_one]
  · exact fun j _ => ((cg.mul (cb j)).mul cd).integrableOn_compact P.compact

/-- Area and scalar integrals agree for compatible finite covers. The
    cross terms are integrated once on each overlap, using the absolute
    Jacobian even if the transition reverses orientation. -/
theorem coverIndependence (A : Cover T ι) (B : Cover T κ) (Y : S → E) (f : S → ℝ)
    (changes : ∀ i j, Transition (A.piece i) (B.piece j))
    (sa : ∀ i x, x ∈ (A.piece i).dom → ContDiffAt ℝ 1 (Y ∘ (A.piece i).chart) x)
    (sb : ∀ j x, x ∈ (B.piece j).dom → ContDiffAt ℝ 1 (Y ∘ (B.piece j).chart) x)
    (fa : ∀ i, ContinuousOn (f ∘ (A.piece i).chart) (A.piece i).dom)
    (fb : ∀ j, ContinuousOn (f ∘ (B.piece j).chart) (B.piece j).dom)
    (ab : ∀ i j, ContinuousOn (B.weight j ∘ (A.piece i).chart) (A.piece i).dom)
    (ba : ∀ j i, ContinuousOn (A.weight i ∘ (B.piece j).chart) (B.piece j).dom) :
    A.integrate Y f = B.integrate Y f := by
  have swap (i : ι) (j : κ) :
      (A.piece i).pull Y (A.weight i * f * B.weight j) =
      (B.piece j).pull Y (B.weight j * f * A.weight i) := by
    rw [← (changes i j).transfer (B.weight j * f * A.weight i)
      (fun s hs => by simp [A.support i s hs]) (fun s hs => by simp [B.support j s hs])
      (fun x hx => (sb j x hx).differentiableAt one_ne_zero)]
    congr 1
    ring
  unfold Cover.integrate
  calc
    _ = ∑ i, ∑ j, (B.piece j).pull Y (B.weight j * f * A.weight i) := by
      apply Finset.sum_congr rfl
      intro i _
      rw [(A.piece i).split B Y (A.weight i * f) (A.into i) ((A.cont i).mul (fa i)) (ab i) (sa i)]
      exact Finset.sum_congr rfl fun j _ => swap i j
    _ = _ := by
      rw [Finset.sum_comm]
      exact Finset.sum_congr rfl fun j _ =>
        ((B.piece j).split A Y (B.weight j * f) (B.into j) ((B.cont j).mul (fb j)) (ba j) (sb j)).symm

/-- A single normal field determines the same signed mean curvature in
    all charts. Values outside the represented set are immaterial. -/
theorem meanGluing (A : Cover T ι) (Y N : S → E)
    (dY : ∀ i x, x ∈ (A.piece i).dom → DifferentiableAt ℝ (Y ∘ (A.piece i).chart) x)
    (dN : ∀ i x, x ∈ (A.piece i).dom → DifferentiableAt ℝ (N ∘ (A.piece i).chart) x) :
    ∃ H : S → ℝ, ∀ i x, x ∈ (A.piece i).dom →
      H ((A.piece i).chart x) = mean (Y ∘ (A.piece i).chart) (N ∘ (A.piece i).chart) x := by
  have pick (s : S) : ∃ r : ℝ, ∀ i x, x ∈ (A.piece i).dom → (A.piece i).chart x = s →
      r = mean (Y ∘ (A.piece i).chart) (N ∘ (A.piece i).chart) x := by
    by_cases found : ∃ i, s ∈ (A.piece i).chart '' (A.piece i).dom
    · obtain ⟨i,x,hx,rfl⟩ := found
      refine ⟨mean (Y ∘ (A.piece i).chart) (N ∘ (A.piece i).chart) x,?_⟩
      intro j y hy eqn
      let t := A.change i j
      have ho : x ∈ (A.piece i).overlap (A.piece j) := ⟨hx,y,hy,eqn⟩
      have h : y = t.map x :=
        (A.piece j).inj hy (t.into ho) (eqn.trans (t.germ _ ho).eq_of_nhds)
      rw [h]
      exact meanChange (t.diff x ho) (t.det x ho) (dY j _ (t.into ho)) (dN j _ (t.into ho))
        ((t.germ x ho).mono fun _ e => congrArg Y e)
        ((t.germ x ho).mono fun _ e => congrArg N e)
    · exact ⟨0,fun i x hx eqn => (found ⟨i,x,hx,eqn⟩).elim⟩
  choose H h using pick
  exact ⟨H,fun i x hx => h _ i x hx rfl⟩

def Patch.family (P : Patch S) (X : ℝ → S → E) (z : ℝ × Plane) :=
  X z.1 (P.chart z.2)

/-- The speed law is local in the extended charts. Across a physical
    boundary one may extend both the stationary family and zero speed.
    Internal edges of chart pieces impose no stationarity requirement. -/
theorem surfaceVariation (A : Cover T ι) (X : ℝ → S → E) (N : S → E) (η : S → ℝ)
    (smooth : ∀ i x, x ∈ (A.piece i).dom → ContDiffAt ℝ 2 ((A.piece i).family X) (0,x))
    (imm : ∀ i x, x ∈ (A.piece i).dom → regular (X 0 ∘ (A.piece i).chart) x)
    (normal : ∀ i x, x ∈ (A.piece i).dom →
      unitNormal (X 0 ∘ (A.piece i).chart) (N ∘ (A.piece i).chart) x)
    (dN : ∀ i x, x ∈ (A.piece i).dom → DifferentiableAt ℝ (N ∘ (A.piece i).chart) x)
    (dη : ∀ i x, x ∈ (A.piece i).dom → DifferentiableAt ℝ (η ∘ (A.piece i).chart) x)
    (d : ∀ i x, x ∈ (A.piece i).dom → ∀ᶠ y in 𝓝 x,
      HasDerivAt (fun t => X t ((A.piece i).chart y))
        (η ((A.piece i).chart y) • N ((A.piece i).chart y)) 0) :
    ∃ H : S → ℝ, (∀ i x, x ∈ (A.piece i).dom →
      H ((A.piece i).chart x) = mean (X 0 ∘ (A.piece i).chart) (N ∘ (A.piece i).chart) x) ∧
    HasDerivAt (fun t => A.integrate (X t) 1)
      (A.integrate (X 0) (fun s => -2 * η s * H s)) 0 := by
  have dY (i) (x) (hx : x ∈ (A.piece i).dom) :
      DifferentiableAt ℝ (X 0 ∘ (A.piece i).chart) x :=
    ((smooth i x hx).differentiableAt two_ne_zero).comp x
      ((differentiableAt_const (0:ℝ)).prodMk differentiableAt_id)
  obtain ⟨H,hH⟩ := meanGluing A (X 0) N dY dN
  refine ⟨H,hH,?_⟩
  unfold Cover.integrate
  apply HasDerivAt.fun_sum
  intro i _
  let P := A.piece i
  have law := weightedNormalVariation P.compact (A.cont i)
    (X := P.family X) (N := N ∘ P.chart) (η := η ∘ P.chart)
    (smooth i) (imm i) (normal i) (dN i) (dη i) (d i)
  rw [mul_one]
  convert law using 1 <;> try rfl
  unfold Patch.pull
  apply setIntegral_congr_fun P.compact.measurableSet
  intro x hx
  simp only [Pi.mul_apply,hH i x hx,Function.comp_apply,mul_assoc]
  rfl

abbrev Space := EuclideanSpace ℝ (Fin 3)
def e (i : Fin 3) : Space := EuclideanSpace.single i 1

def radial (x : Plane) := Real.cos x.1 • e 0 + Real.sin x.1 • e 1
def angular (x : Plane) := (-Real.sin x.1) • e 0 + Real.cos x.1 • e 1
def wall (x : Plane) := radial x + x.2 • e 2

def deform (f : Plane → ℝ) (z : ℝ × Plane) :=
  wall z.2 + z.1 • (f z.2 • radial z.2)

theorem frame (x : Plane) :
    tangent radial x basisU = angular x ∧ tangent radial x basisV = 0 ∧
    tangent wall x basisU = angular x ∧ tangent wall x basisV = e 2 := by
  have first := hasFDerivAt_fst (𝕜 := ℝ) (p := x)
  have second := hasFDerivAt_snd (𝕜 := ℝ) (p := x)
  have r := (first.cos.smul_const (e 0)).add (first.sin.smul_const (e 1))
  change HasFDerivAt radial _ x at r
  have w := r.add (second.smul_const (e 2))
  change HasFDerivAt wall _ x at w
  simp [tangent,r.fderiv,w.fderiv,basisU,basisV,angular]

theorem geometry (x : Plane) :
    regular wall x ∧ unitNormal wall radial x ∧ density wall x = 1 ∧
      mean wall radial x = -1/2 := by
  have h : ∀ i j : Fin 3, ⟪e i,e j⟫ = if i = j then 1 else 0 := by
    intro i j
    simp [e,EuclideanSpace.inner_single_left,PiLp.single_apply]
  have rr : ⟪radial x,radial x⟫ = 1 := by
    simp only [radial,inner_add_left,inner_add_right,real_inner_smul_left,real_inner_smul_right,h]
    norm_num
    nlinarith [Real.sin_sq_add_cos_sq x.1]
  have aa : ⟪angular x,angular x⟫ = 1 := by
    simp only [angular,inner_add_left,inner_add_right,real_inner_smul_left,real_inner_smul_right,h]
    norm_num
    nlinarith [Real.sin_sq_add_cos_sq x.1]
  have ra : ⟪radial x,angular x⟫ = 0 := by
    simp only [radial,angular,inner_add_left,inner_add_right,
      real_inner_smul_left,real_inner_smul_right,h]
    norm_num
    ring
  have rz : ⟪radial x,e 2⟫ = 0 := by simp [radial,inner_add_left,real_inner_smul_left,h]
  have az : ⟪angular x,e 2⟫ = 0 := by simp [angular,inner_add_left,real_inner_smul_left,h]
  obtain ⟨ru,rv,wu,wv⟩ := frame x
  simp only [regular,unitNormal,density,mean,gram,cofactor,ru,rv,wu,wv,rr,aa,ra,rz,az,h]
  norm_num

theorem cylinder (hK : IsCompact K) (smooth : ContDiff ℝ 2 η)
    (support : tsupport η ⊆ interior K) :
    HasDerivAt (fun t => area K (slice (deform η) t)) (∫ x in K, η x) 0 := by
  have base : slice (deform η) 0 = wall := by ext x; simp [slice,deform]
  have H : ContDiff ℝ 2 (deform η) := by unfold deform wall radial; fun_prop
  have R : ContDiff ℝ 2 radial := by unfold radial; fun_prop
  have fixed (x) (hx : x ∈ frontier K) :
      ∀ᶠ y in 𝓝 x, ∀ᶠ t in 𝓝 (0:ℝ), deform η (t,y) = deform η (0,y) := by
    have vanish := notMem_tsupport_iff_eventuallyEq.mp (mt (@support x) hx.2)
    filter_upwards [vanish] with y hy
    change η y = 0 at hy
    exact Eventually.of_forall fun t => by simp [deform,hy]
  have d (x : Plane) : HasDerivAt (fun t => deform η (t,x)) (η x • radial x) 0 := by
    simpa only [deform,zero_add,one_smul] using!
      (hasDerivAt_const (0:ℝ) (wall x)).add
        ((hasDerivAt_id' (0:ℝ)).smul_const (η x • radial x))
  have law := firstVariation (N := radial) hK (fun _ _ => H.contDiffAt)
    (fun x _ => by rw [base]; exact (geometry x).1)
    (fun x _ => by rw [base]; exact (geometry x).2.1)
    (fun _ _ => R.differentiable two_ne_zero _)
    (fun _ _ => smooth.differentiable two_ne_zero _) support fixed (fun x _ => d x)
  rw [base] at law
  convert law using 1
  apply setIntegral_congr_fun hK.measurableSet
  intro x _
  simp only [(geometry x).2.2.1,(geometry x).2.2.2]
  ring

def patch := closedBall (0:Plane) 2

/-- C² cutoff on the unit disk. Real powers at negative base use the
    cosine branch, which vanishes at exponent 5/2. -/
def speed (x : Plane) := (1 - x.1^2 - x.2^2) ^ ((5:ℝ)/2)

theorem speedSmooth : ContDiff ℝ 2 speed := by
  have h : ContDiff ℝ 2 (fun x : Plane => 1 - x.1^2 - x.2^2) := by fun_prop
  exact h.rpow_const_of_le (m := 2) (by norm_num : ((2:ℕ):ℝ) ≤ 5/2)

theorem cutoff {x : Plane} (h : 1 - x.1^2 - x.2^2 < 0) : speed x = 0 := by
  rw [speed,Real.rpow_def_of_neg h,
    show 5/2 * Real.pi = Real.pi/2 + 2 * Real.pi by ring,
    Real.cos_add_two_pi,Real.cos_pi_div_two,mul_zero]

theorem inside : tsupport speed ⊆ interior patch := by
  have sub : tsupport speed ⊆ {x : Plane | 0 ≤ 1 - x.1^2 - x.2^2} := by
    apply closure_minimal _ (isClosed_le continuous_const (by fun_prop))
    intro x hx
    exact le_of_not_gt fun h => hx (cutoff h)
  intro x hx
  have hx' : 0 ≤ 1 - x.1^2 - x.2^2 := sub hx
  apply mem_interior_iff_mem_nhds.mpr
  apply closedBall_mem_nhds_of_mem
  rw [mem_ball,dist_zero_right,Prod.norm_def,max_lt_iff]
  simp only [Real.norm_eq_abs,abs_lt]
  constructor <;> constructor <;> nlinarith [sq_nonneg x.1,sq_nonneg x.2]

theorem integralPositive : 0 < ∫ x in patch, speed x := by
  have pos (x : Plane) : 0 ≤ speed x := by
    rcases le_or_gt 0 (1 - x.1^2 - x.2^2) with h|h
    · exact Real.rpow_nonneg h _
    · exact (cutoff h).ge
  have integrable : IntegrableOn speed patch :=
    speedSmooth.continuous.continuousOn.integrableOn_compact (isCompact_closedBall _ _)
  apply (setIntegral_pos_iff_support_of_nonneg_ae (Eventually.of_forall pos) integrable).mpr
  have hz : speed 0 ≠ 0 := by norm_num [speed]
  have mem : Function.support speed ∈ 𝓝 (0:Plane) :=
    speedSmooth.continuous.continuousAt (isOpen_ne.mem_nhds hz)
  exact Measure.measure_pos_of_mem_nhds volume (inter_mem mem (closedBall_mem_nhds _ (by norm_num)))

/-- An outward perturbation of the cylinder has strictly positive first
    variation, ruling out the opposite curvature sign and a missing term. -/
theorem wrongSign :
    let A := fun t => area patch (slice (deform speed) t)
    HasDerivAt A (∫ x in patch, speed x) 0 ∧
    ¬ HasDerivAt A (-(∫ x in patch, speed x)) 0 ∧ ¬ HasDerivAt A 0 0 := by
  have h := cylinder (isCompact_closedBall _ _) speedSmooth inside
  refine ⟨h,fun wrong => ?_,fun flat => integralPositive.ne' (h.unique flat)⟩
  exact (ne_of_gt (lt_trans (neg_neg_of_pos integralPositive) integralPositive)) (h.unique wrong)

def shear (x : Plane) : Plane := (x.1 + x.2,x.2)

/-- Shearing the cylinder chart keeps its true mean curvature fixed.
    Dropping the mixed terms gives a factor of three error at the origin. -/
theorem missingMixed :
    let Y := wall ∘ shear
    let M := radial ∘ shear
    let u := tangent Y 0 basisU
    let v := tangent Y 0 basisV
    let a := tangent M 0 basisU
    let b := tangent M 0 basisV
    density Y 0 = 1 ∧ mean Y M 0 = -1/2 ∧
      (-(⟪a,u⟫ * ⟪v,v⟫ + ⟪b,v⟫ * ⟪u,u⟫)) / (2 * gram u v) = -3/2 := by
  have fst := hasFDerivAt_fst (𝕜 := ℝ) (p := (0:Plane))
  have snd := hasFDerivAt_snd (𝕜 := ℝ) (p := (0:Plane))
  have d := (fst.add snd).prodMk snd
  change HasFDerivAt shear _ 0 at d
  have det : (fderiv ℝ shear 0).det = 1 := by
    rw [planeDet,d.fderiv]
    norm_num [basisU,basisV]
  have dw : DifferentiableAt ℝ wall (shear 0) := by unfold wall radial; fun_prop
  have dr : DifferentiableAt ℝ radial (shear 0) := by unfold radial; fun_prop
  have c := meanChange d.differentiableAt (by rw [det]; norm_num)
    dw dr EventuallyEq.rfl EventuallyEq.rfl
  have a := densityChange d.differentiableAt dw EventuallyEq.rfl
  dsimp only
  rw [a,det,abs_one,(geometry _).2.2.1,c,(geometry _).2.2.2]
  have h : ∀ i j : Fin 3, ⟪e i,e j⟫ = if i = j then 1 else 0 := by
    intro i j
    simp [e,EuclideanSpace.inner_single_left,PiLp.single_apply]
  obtain ⟨ru,rv,wu,wv⟩ := frame (shear 0)
  simp only [tangentChange d.differentiableAt dw EventuallyEq.rfl,
    tangentChange d.differentiableAt dr EventuallyEq.rfl,ru,rv,wu,wv,d.fderiv]
  simp [basisU,basisV,shear,angular]
  simp only [← real_inner_self_eq_norm_sq,gram,inner_add_left,inner_add_right,h]
  norm_num

end
end NyeStack.AreaVariation
```
