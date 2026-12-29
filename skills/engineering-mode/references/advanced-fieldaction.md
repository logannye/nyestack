# First variation of a free scalar field

Real classical fields on finite Cartesian spacetime boxes with Lebesgue volume. The field is globally C² and tests are globally C¹. Stationarity fixes every face, including both time slices. The 3+1 specialization uses signature (+,−,−,−) and c = ℏ = 1. This result does not establish uniqueness for prescribed initial data, quantization or an infinite-volume limit.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Analysis.Calculus.ContDiff.Deriv
import Mathlib.Analysis.Calculus.ContDiff.Operations
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.Calculus.Deriv.Pow
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Deriv
import Mathlib.MeasureTheory.Integral.DivergenceTheorem
import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-!
# First variation of a free real scalar field

Cartesian spacetime has one time coordinate and d spatial coordinates. Integrals use
Lebesgue measure on a closed finite box. Fixed real coefficients allow any diagonal
kinetic term. The physical specialization takes signature (+,−,−,−) and c = ℏ = 1.
The action is exactly quadratic along each variation, so no derivative under the
integral sign is needed. The boundary contribution is retained until tests are fixed.
-/

noncomputable section

namespace NyeStack.FieldAction

open MeasureTheory Set Filter Topology

abbrev Space (d : ℕ) := Fin (d + 1) → ℝ
abbrev Field (d : ℕ) := Space d → ℝ

variable {d : ℕ} {u v : Field d} {a b : Space d}

def coord (u : Field d) (i : Fin (d + 1)) (x : Space d) : ℝ :=
  fderiv ℝ u x (Pi.single i 1)

def shift (u v : Field d) (t : ℝ) : Field d := fun x => u x + t * v x

def polar (s : Space d) (m : ℝ) (u v : Field d) (x : Space d) : ℝ :=
  (∑ i, s i * coord u i x * coord v i x) - m ^ 2 * u x * v x

def density (s : Space d) (m : ℝ) (u : Field d) (x : Space d) : ℝ :=
  polar s m u u x / 2

def action (a b s : Space d) (m : ℝ) (u : Field d) : ℝ :=
  ∫ x in Icc a b, density s m u x

def equation (s : Space d) (m : ℝ) (u : Field d) (x : Space d) : ℝ :=
  (∑ i, s i * coord (coord u i) i x) + m ^ 2 * u x

theorem coordContinuous (hu : ContDiff ℝ 1 u) (i : Fin (d + 1)) :
    Continuous (coord u i) :=
  (hu.continuous_fderiv one_ne_zero).clm_apply continuous_const

theorem coordSmooth (hu : ContDiff ℝ 2 u) (i : Fin (d + 1)) :
    ContDiff ℝ 1 (coord u i) :=
  (hu.fderiv_right (m := 1) le_rfl).clm_apply contDiff_const

theorem polarContinuous (s : Space d) (m : ℝ) (hu : ContDiff ℝ 1 u)
    (hv : ContDiff ℝ 1 v) : Continuous (polar s m u v) := by
  unfold polar
  exact (continuous_finsetSum _ fun i _ =>
    (continuous_const.mul (coordContinuous hu i)).mul (coordContinuous hv i)).sub
    ((continuous_const.mul hu.continuous).mul hv.continuous)

theorem equationContinuous (s : Space d) (m : ℝ) (hu : ContDiff ℝ 2 u) :
    Continuous (equation s m u) := by
  unfold equation
  exact (continuous_finsetSum _ fun i _ =>
    continuous_const.mul (coordContinuous (coordSmooth hu i) i)).add
    (continuous_const.mul hu.continuous)

theorem coordShift (hu : ContDiff ℝ 1 u) (hv : ContDiff ℝ 1 v)
    (t : ℝ) (i : Fin (d + 1)) (x : Space d) :
    coord (shift u v t) i x = coord u i x + t * coord v i x := by
  have h := (hu.differentiable one_ne_zero x).hasFDerivAt.add
    ((hv.differentiable one_ne_zero x).hasFDerivAt.const_mul t)
  change fderiv ℝ (u + fun y => t * v y) x (Pi.single i 1) = _
  rw [h.fderiv]
  rfl

theorem densityShift (s : Space d) (m : ℝ) (hu : ContDiff ℝ 1 u)
    (hv : ContDiff ℝ 1 v) (t : ℝ) (x : Space d) :
    density s m (shift u v t) x =
      density s m u x + t * polar s m u v x + t ^ 2 * density s m v x := by
  have h : (∑ i, s i * coord (shift u v t) i x * coord (shift u v t) i x) =
      (∑ i, s i * coord u i x * coord u i x) +
      2 * t * (∑ i, s i * coord u i x * coord v i x) +
      t ^ 2 * (∑ i, s i * coord v i x * coord v i x) := by
    rw [Finset.mul_sum, Finset.mul_sum, ← Finset.sum_add_distrib, ← Finset.sum_add_distrib]
    refine Finset.sum_congr rfl fun i _ => ?_
    rw [coordShift hu hv]
    ring
  unfold density polar
  rw [h]
  unfold shift
  ring

theorem actionShift (a b s : Space d) (m : ℝ) (hu : ContDiff ℝ 1 u)
    (hv : ContDiff ℝ 1 v) (t : ℝ) :
    action a b s m (shift u v t) =
      action a b s m u + t * (∫ x in Icc a b, polar s m u v x) +
      t ^ 2 * action a b s m v := by
  have iu : Integrable (density s m u) (volume.restrict (Icc a b)) :=
    ((polarContinuous s m hu hu).div_const 2).integrableOn_Icc
  have iv : Integrable (density s m v) (volume.restrict (Icc a b)) :=
    ((polarContinuous s m hv hv).div_const 2).integrableOn_Icc
  have ip : Integrable (polar s m u v) (volume.restrict (Icc a b)) :=
    (polarContinuous s m hu hv).integrableOn_Icc
  have iup : Integrable (fun x => density s m u x + t * polar s m u v x)
      (volume.restrict (Icc a b)) := iu.add (ip.const_mul t)
  simp only [action, densityShift s m hu hv]
  rw [integral_add iup (iv.const_mul (t ^ 2)),
    integral_add iu (ip.const_mul t), integral_const_mul, integral_const_mul]

theorem firstVariation (a b s : Space d) (m : ℝ) (hu : ContDiff ℝ 1 u)
    (hv : ContDiff ℝ 1 v) :
    HasDerivAt (fun t => action a b s m (shift u v t))
      (∫ x in Icc a b, polar s m u v x) 0 := by
  simp_rw [actionShift a b s m hu hv]
  have h := ((hasDerivAt_const (0 : ℝ) (action a b s m u)).add
    ((hasDerivAt_id' (0 : ℝ)).mul_const (∫ x in Icc a b, polar s m u v x))).add
    (((hasDerivAt_id' (0 : ℝ)).pow 2).mul_const (action a b s m v))
  simpa [Pi.add_def] using h

/-- Multiply each momentum component by the test field before taking divergence. -/
def current (s : Space d) (u v : Field d) (i : Fin (d + 1)) (x : Space d) : ℝ :=
  s i * coord u i x * v x

def divergence (s : Space d) (u v : Field d) (x : Space d) : ℝ :=
  ∑ i, coord (current s u v i) i x

/-- Upper face minus lower face in every coordinate, including time. -/
def flux (a b s : Space d) (u v : Field d) : ℝ :=
  ∑ i, ((∫ y in Icc (a ∘ i.succAbove) (b ∘ i.succAbove),
    current s u v i (i.insertNth (b i) y)) -
    ∫ y in Icc (a ∘ i.succAbove) (b ∘ i.succAbove), current s u v i (i.insertNth (a i) y))

theorem currentSmooth (s : Space d) (hu : ContDiff ℝ 2 u) (hv : ContDiff ℝ 1 v)
    (i : Fin (d + 1)) : ContDiff ℝ 1 (current s u v i) :=
  (contDiff_const.mul (coordSmooth hu i)).mul hv

theorem currentProduct (s : Space d) (hu : ContDiff ℝ 2 u) (hv : ContDiff ℝ 1 v)
    (i : Fin (d + 1)) (x : Space d) :
    coord (current s u v i) i x =
      s i * coord (coord u i) i x * v x + s i * coord u i x * coord v i x := by
  have h := (((coordSmooth hu i).differentiable one_ne_zero x).hasFDerivAt.const_mul
    (s i)).mul (hv.differentiable one_ne_zero x).hasFDerivAt
  change fderiv ℝ ((fun y => s i * coord u i y) * v) x (Pi.single i 1) = _
  rw [h.fderiv]
  change s i * coord u i x * coord v i x + v x * (s i * coord (coord u i) i x) = _
  ring

theorem polarIdentity (s : Space d) (m : ℝ) (hu : ContDiff ℝ 2 u) (hv : ContDiff ℝ 1 v)
    (x : Space d) :
    polar s m u v x = divergence s u v x - equation s m u x * v x := by
  simp only [polar, divergence, equation, currentProduct s hu hv, Finset.sum_add_distrib,
    add_mul, Finset.sum_mul]
  ring

theorem divergenceContinuous (s : Space d) (hu : ContDiff ℝ 2 u) (hv : ContDiff ℝ 1 v) :
    Continuous (divergence s u v) :=
  continuous_finsetSum _ fun i _ => coordContinuous (currentSmooth s hu hv i) i

theorem integratedDivergence (hab : a ≤ b) (s : Space d) (hu : ContDiff ℝ 2 u)
    (hv : ContDiff ℝ 1 v) :
    (∫ x in Icc a b, divergence s u v x) = flux a b s u v :=
  integral_divergence_of_hasFDerivAt_off_countable' a b hab (current s u v)
    (fun i => fderiv ℝ (current s u v i)) ∅ countable_empty
    (fun i => (currentSmooth s hu hv i).continuous.continuousOn)
    (fun x _ i => ((currentSmooth s hu hv i).differentiable one_ne_zero x).hasFDerivAt)
    (divergenceContinuous s hu hv).integrableOn_Icc

theorem variationWithFlux (hab : a ≤ b) (s : Space d) (m : ℝ) (hu : ContDiff ℝ 2 u)
    (hv : ContDiff ℝ 1 v) :
    HasDerivAt (fun t => action a b s m (shift u v t))
      (flux a b s u v - ∫ x in Icc a b, equation s m u x * v x) 0 := by
  have h := firstVariation a b s m (hu.of_le (by norm_num)) hv
  have hi : Integrable (divergence s u v) (volume.restrict (Icc a b)) :=
    (divergenceContinuous s hu hv).integrableOn_Icc
  have hj : Integrable (fun x => equation s m u x * v x) (volume.restrict (Icc a b)) :=
    ((equationContinuous s m hu).mul hv.continuous).integrableOn_Icc
  simp_rw [polarIdentity s m hu hv] at h
  rwa [integral_sub hi hj, integratedDivergence hab s hu hv] at h

def ZeroTrace (a b : Space d) (v : Field d) : Prop :=
  ∀ x ∈ Icc a b, ∀ i, x i = a i ∨ x i = b i → v x = 0

def inside (a b : Space d) : Set (Space d) :=
  univ.pi fun i => Ioo (a i) (b i)

theorem insideOpen (a b : Space d) : IsOpen (inside a b) :=
  isOpen_set_pi finite_univ fun _ _ => isOpen_Ioo

theorem insideClosedBox (a b : Space d) : inside a b ⊆ Icc a b := by
  intro x hx
  exact ⟨fun i => (hx i (mem_univ i)).1.le, fun i => (hx i (mem_univ i)).2.le⟩

theorem fluxZero (hab : a ≤ b) (s : Space d) (u : Field d) (hz : ZeroTrace a b v) :
    flux a b s u v = 0 := by
  refine Finset.sum_eq_zero fun i _ => ?_
  have face : ∀ z : ℝ, z = a i ∨ z = b i →
      (∫ y in Icc (a ∘ i.succAbove) (b ∘ i.succAbove),
        current s u v i (i.insertNth z y)) = 0 := by
    intro z he
    apply setIntegral_eq_zero_of_forall_eq_zero
    intro y hy
    have hz' : a i ≤ z ∧ z ≤ b i := by
      rcases he with rfl | rfl
      · exact ⟨le_rfl, hab i⟩
      · exact ⟨hab i, le_rfl⟩
    have hm : (i.insertNth z y : Space d) ∈ Icc a b :=
      ⟨Fin.le_insertNth_iff.mpr ⟨hz'.1, hy.1⟩, Fin.insertNth_le_iff.mpr ⟨hz'.2, hy.2⟩⟩
    have hv := hz _ hm i (by rw [Fin.insertNth_apply_same]; exact he)
    rw [current, hv, mul_zero]
  rw [face _ (Or.inr rfl), face _ (Or.inl rfl), sub_zero]

theorem fixedVariation (hab : a ≤ b) (s : Space d) (m : ℝ) (hu : ContDiff ℝ 2 u)
    (hv : ContDiff ℝ 1 v) (hz : ZeroTrace a b v) :
    HasDerivAt (fun t => action a b s m (shift u v t))
      (-(∫ x in Icc a b, equation s m u x * v x)) 0 := by
  simpa only [fluxZero hab s u hz, zero_sub] using variationWithFlux hab s m hu hv

/-- A C¹ cutoff that is positive exactly on the positive half-line. -/
def cut (x : ℝ) : ℝ := ∫ t in (0 : ℝ)..x, max t 0

theorem cutSmooth : ContDiff ℝ 1 cut := by
  have hc : Continuous (fun t : ℝ => max t 0) := continuous_id.max continuous_const
  have hd : ∀ x : ℝ, HasDerivAt cut (max x 0) x :=
    fun x => intervalIntegral.integral_hasDerivAt_right (hc.intervalIntegrable 0 x)
      (hc.stronglyMeasurableAtFilter volume (𝓝 x)) hc.continuousAt
  refine contDiff_one_iff_deriv.mpr ⟨fun x => (hd x).differentiableAt, ?_⟩
  rw [show deriv cut = fun x => max x 0 from funext fun x => (hd x).deriv]
  exact hc

theorem cutZero {x : ℝ} (hx : x ≤ 0) : cut x = 0 := by
  have h : EqOn (fun t : ℝ => max t 0) (fun _ => 0) (uIcc 0 x) := by
    rw [uIcc_of_ge hx]
    exact fun _ ht => max_eq_right ht.2
  rw [cut, intervalIntegral.integral_congr h]
  simp

theorem cutPositive {x : ℝ} (hx : 0 < x) : 0 < cut x :=
  intervalIntegral.integral_pos hx (continuous_id.max continuous_const).continuousOn
    (fun _ _ => le_max_right _ _) ⟨x, ⟨hx.le, le_rfl⟩, hx.trans_le (le_max_left _ _)⟩

def bump (p : Space d) (r : ℝ) : Field d := fun y =>
  ∏ i, cut (r ^ 2 - (y i - p i) ^ 2)

theorem bumpSmooth (p : Space d) (r : ℝ) : ContDiff ℝ 1 (bump p r) := by
  unfold bump
  refine contDiff_prod fun i _ => ?_
  exact cutSmooth.comp (contDiff_const.sub
    (((contDiff_apply ℝ (fun _ : Fin (d + 1) => ℝ) i).sub contDiff_const).pow 2))

theorem bumpNonneg (p : Space d) (r : ℝ) (y : Space d) : 0 ≤ bump p r y := by
  refine Finset.prod_nonneg fun i _ => ?_
  rcases le_or_gt (r ^ 2 - (y i - p i) ^ 2) 0 with h | h
  · exact (cutZero h).ge
  · exact (cutPositive h).le

theorem bumpPositive (p : Space d) {r : ℝ} (hr : 0 < r) : 0 < bump p r p := by
  refine Finset.prod_pos fun _ _ => cutPositive ?_
  simpa using sq_pos_of_pos hr

theorem bumpSupport {p y : Space d} {r : ℝ} (hr : 0 < r) (hy : bump p r y ≠ 0) :
    y ∈ Metric.ball p r := by
  refine (dist_pi_lt_iff hr).mpr fun i => ?_
  have hi : cut (r ^ 2 - (y i - p i) ^ 2) ≠ 0 :=
    Finset.prod_ne_zero_iff.mp hy i (Finset.mem_univ i)
  have h : 0 < r ^ 2 - (y i - p i) ^ 2 := lt_of_not_ge (fun hm => hi (cutZero hm))
  rw [Real.dist_eq, abs_lt]
  constructor <;> nlinarith [sq_nonneg (y i - p i - r), sq_nonneg (y i - p i + r)]

/-- A continuous residual is determined pointwise in the interior by tests that
vanish on all faces. The localized test stays inside a region of fixed sign. -/
theorem fundamentalLemma {R : Field d} (hR : Continuous R)
    (h : ∀ v : Field d, ContDiff ℝ 1 v → ZeroTrace a b v →
      (∫ x in Icc a b, R x * v x) = 0) :
    ∀ p ∈ inside a b, R p = 0 := by
  intro p hp
  by_contra hn
  have hm : 0 < R p * R p := mul_self_pos.mpr hn
  have ho : IsOpen (inside a b ∩ {y | 0 < R y * R p}) :=
    (insideOpen a b).inter (isOpen_lt continuous_const (hR.mul continuous_const))
  obtain ⟨r, hr, hsub⟩ := Metric.mem_nhds_iff.mp (ho.mem_nhds ⟨hp, hm⟩)
  let v : Field d := fun y => R p * bump p r y
  have hv : ContDiff ℝ 1 v := contDiff_const.mul (bumpSmooth p r)
  have hz : ZeroTrace a b v := by
    intro y _ i he
    have hzero : bump p r y = 0 := by
      by_contra hb
      have hi := (hsub (bumpSupport hr hb)).1 i (mem_univ i)
      exact he.elim hi.1.ne' hi.2.ne
    exact mul_eq_zero_of_right _ hzero
  have hpos : 0 ≤ (fun x => R x * v x) := by
    intro x
    change 0 ≤ R x * (R p * bump p r x)
    rw [← mul_assoc]
    by_cases hb : bump p r x = 0
    · rw [hb, mul_zero]
    · exact mul_nonneg (le_of_lt (hsub (bumpSupport hr hb)).2) (bumpNonneg p r x)
  have hc : Continuous (fun x => R x * v x) := hR.mul hv.continuous
  have ha : (fun x => R x * v x) =ᵐ[volume.restrict (Icc a b)] 0 :=
    (integral_eq_zero_iff_of_nonneg hpos hc.integrableOn_Icc).mp (h v hv hz)
  have ht : (fun x => R x * v x) =ᵐ[volume.restrict (inside a b)] 0 :=
    ae_restrict_of_ae_restrict_of_subset (insideClosedBox a b) ha
  have he : R p * v p = 0 :=
    Measure.eqOn_open_of_ae_eq ht (insideOpen a b) hc.continuousOn continuousOn_const hp
  have hpv : 0 < R p * v p := by
    rw [show v p = R p * bump p r p from rfl, ← mul_assoc]
    exact mul_pos hm (bumpPositive p hr)
  exact hpv.ne he.symm

def Stationary (a b s : Space d) (m : ℝ) (u : Field d) : Prop :=
  ∀ v : Field d, ContDiff ℝ 1 v → ZeroTrace a b v →
    HasDerivAt (fun t => action a b s m (shift u v t)) 0 0

theorem stationaryIff (hab : a ≤ b) (s : Space d) (m : ℝ) (hu : ContDiff ℝ 2 u) :
    Stationary a b s m u ↔ ∀ x ∈ inside a b, equation s m u x = 0 := by
  constructor
  · intro h
    refine fundamentalLemma (equationContinuous s m hu) fun v hv hz => ?_
    exact neg_eq_zero.mp ((fixedVariation hab s m hu hv hz).unique (h v hv hz))
  · intro he v hv hz
    have h : (∫ x in Icc a b, equation s m u x * v x) = 0 := by
      apply setIntegral_eq_zero_of_forall_eq_zero
      intro x hx
      by_cases hn : v x = 0
      · exact mul_eq_zero_of_right _ hn
      have hi : x ∈ inside a b := by
        intro i _
        exact ⟨lt_of_le_of_ne (hx.1 i) (fun e => hn (hz x hx i (Or.inl e.symm))),
          lt_of_le_of_ne (hx.2 i) (fun e => hn (hz x hx i (Or.inr e)))⟩
      exact mul_eq_zero_of_left (he x hi) _
    simpa only [h, neg_zero] using fixedVariation hab s m hu hv hz

/-- Time is coordinate 0 and the three spatial coordinates have negative sign. -/
def minkowski : Space 3 := fun i => if i = 0 then 1 else -1

def spatialLaplacian (u : Field 3) (x : Space 3) : ℝ :=
  coord (coord u 1) 1 x + coord (coord u 2) 2 x + coord (coord u 3) 3 x

theorem minkowskiFormula (m : ℝ) (u : Field 3) (x : Space 3) :
    equation minkowski m u x =
      coord (coord u 0) 0 x - spatialLaplacian u x + m ^ 2 * u x := by
  simp [equation, minkowski, spatialLaplacian, Fin.sum_univ_succ]
  ring

/-- The classical Klein–Gordon equation is necessary and sufficient for stationarity
under all globally C¹ variations vanishing on the spacetime boundary. -/
theorem kleinGordon {a b : Space 3} {u : Field 3} (hab : a ≤ b) (m : ℝ)
    (hu : ContDiff ℝ 2 u) :
    Stationary a b minkowski m u ↔
      ∀ x ∈ inside a b, coord (coord u 0) 0 x - spatialLaplacian u x + m ^ 2 * u x = 0 := by
  simp only [stationaryIff hab minkowski m hu, minkowskiFormula]

/-- The massless solution u(t,x) = t illustrates why the boundary restriction matters. -/
def time : Field 3 := fun x => x 0

theorem timeSmooth : ContDiff ℝ 2 time :=
  contDiff_apply ℝ (fun _ : Fin (3 + 1) => ℝ) 0

theorem timePartial (i : Fin (3 + 1)) :
    coord time i = fun _ => if i = 0 then 1 else 0 := by
  funext x
  unfold coord time
  rw [(hasFDerivAt_apply (𝕜 := ℝ) 0 x).fderiv]
  change (Pi.single i 1 : Space 3) 0 = _
  simp [Pi.single_apply, eq_comm]

theorem masslessTime (x : Space 3) : equation minkowski 0 time x = 0 := by
  simp [equation, timePartial, coord]

theorem unrestrictedDerivative :
    HasDerivAt (fun t => action 0 1 minkowski 0 (shift time time t)) 1 0 := by
  have hc : ContDiff ℝ 1 time := timeSmooth.of_le (by norm_num)
  have hp : ∀ x, polar minkowski 0 time time x = 1 := by
    intro x
    simp [polar, timePartial, minkowski]
  have hi : (∫ x in Icc (0 : Space 3) 1, polar minkowski 0 time time x) = 1 := by
    simp [hp, Measure.real, Real.volume_Icc_pi]
  rw [← hi]
  exact firstVariation 0 1 minkowski 0 hc hc

theorem boundaryRequired :
    Stationary 0 1 minkowski 0 time ∧ ¬ ZeroTrace 0 1 time ∧
    ¬ HasDerivAt (fun t => action 0 1 minkowski 0 (shift time time t)) 0 0 := by
  have hab : (0 : Space 3) ≤ 1 := fun _ => zero_le_one
  refine ⟨(stationaryIff hab minkowski 0 timeSmooth).mpr (fun x _ => masslessTime x), ?_, ?_⟩
  · intro hz
    exact one_ne_zero (hz 1 ⟨hab, le_rfl⟩ 0 (Or.inr rfl))
  · exact fun h => one_ne_zero (unrestrictedDerivative.unique h)

/-- A phase covector gives a reusable sign check for massive and massless modes. -/
def mode (k : Space d →L[ℝ] ℝ) : Field d := fun x => Real.cos (k x)

def component (k : Space d →L[ℝ] ℝ) (i : Fin (d + 1)) : ℝ := k (Pi.single i 1)

theorem modeSmooth (k : Space d →L[ℝ] ℝ) : ContDiff ℝ 2 (mode k) :=
  k.contDiff.cos

theorem modePartial (k : Space d →L[ℝ] ℝ) (i : Fin (d + 1)) :
    coord (mode k) i = fun x => -component k i * Real.sin (k x) := by
  funext x
  unfold coord mode
  rw [k.hasFDerivAt.cos.fderiv]
  change -Real.sin (k x) * component k i = _
  ring

theorem modeSecond (k : Space d →L[ℝ] ℝ) (i : Fin (d + 1)) (x : Space d) :
    coord (coord (mode k) i) i x = -(component k i ^ 2) * mode k x := by
  rw [modePartial]
  unfold coord
  rw [(k.hasFDerivAt.sin.const_mul (-component k i)).fderiv]
  change -component k i * (mode k x * component k i) = _
  ring

theorem modeEquation (s : Space d) (m : ℝ) (k : Space d →L[ℝ] ℝ) (x : Space d) :
    equation s m (mode k) x = (m ^ 2 - ∑ i, s i * component k i ^ 2) * mode k x := by
  simp only [equation, modeSecond, ← mul_assoc, mul_neg, Finset.sum_neg_distrib,
    ← Finset.sum_mul]
  ring

/-- An interior origin fixes a nonzero amplitude for the necessary direction. -/
theorem modeStationary (hab : a ≤ b) (ho : 0 ∈ inside a b)
    (s : Space d) (m : ℝ) (k : Space d →L[ℝ] ℝ) :
    Stationary a b s m (mode k) ↔ (∑ i, s i * component k i ^ 2) = m ^ 2 := by
  rw [stationaryIff hab s m (modeSmooth k)]
  constructor
  · intro h
    have h0 := h 0 ho
    rw [modeEquation] at h0
    exact (sub_eq_zero.mp (by simpa [mode] using h0)).symm
  · intro h x _
    rw [modeEquation, h, sub_self, zero_mul]

theorem dispersion {a b : Space 3} (hab : a ≤ b) (ho : 0 ∈ inside a b)
    (m : ℝ) (k : Space 3 →L[ℝ] ℝ) :
    Stationary a b minkowski m (mode k) ↔
      component k 0 ^ 2 = component k 1 ^ 2 + component k 2 ^ 2 + component k 3 ^ 2 + m ^ 2 := by
  rw [modeStationary hab ho minkowski m k]
  simp [minkowski, Fin.sum_univ_succ]
  constructor <;> intro h <;> linarith

/-- The spatially constant unit-frequency mode checks the sign of the mass term. -/
def unitTime : Space 3 →L[ℝ] ℝ := ContinuousLinearMap.proj 0

theorem restMode {a b : Space 3} (hab : a ≤ b) (ho : 0 ∈ inside a b) :
    Stationary a b minkowski 1 (mode unitTime) ∧
    ¬ Stationary a b minkowski 0 (mode unitTime) := by
  rw [dispersion hab ho, dispersion hab ho]
  norm_num [component, unitTime, Pi.single_apply]

end NyeStack.FieldAction
```
