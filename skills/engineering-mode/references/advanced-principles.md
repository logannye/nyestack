# Stationary rays and elastic trial fields

A ray crosses a plane once between two homogeneous isotropic media. Both normal distances, the refractive indices and reference speed are positive. Stiffness is compared on every strain through its quadratic energy. Compatible fluctuations form a linear space and the constant strain must be admissible. The finite result assumes an attained minimum. The volume result assumes an energy infimum, normalized volume and integrable trial fields.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.Calculus.LocalExtr.Basic
import Mathlib.Analysis.SpecialFunctions.Sqrt
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Arctan
import Mathlib.LinearAlgebra.BilinearForm.Basic
import Mathlib.MeasureTheory.Integral.Bochner.Basic
import Mathlib.Tactic.FieldSimp
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

/-!
# Stationary optical paths and elastic trial fields

Both objectives admit a supporting affine function along each admissible
line. This gives a global comparison from the first variation and, in the
opposite direction, a vanishing first variation at a minimum.
-/

namespace NyeStack.Principles
noncomputable section
open Real

/-- No convexity of the whole line is needed if the tangent at zero supports the graph. -/
theorem supportingLine {f : ℝ → ℝ} {m : ℝ} (hd : HasDerivAt f m 0)
    (support : ∀ t, f 0 + m * t ≤ f t) :
    (HasDerivAt f 0 0 ↔ m = 0) ∧ ((∀ t, f 0 ≤ f t) ↔ m = 0) := by
  refine ⟨⟨fun h => hd.unique h, fun h => h ▸ hd⟩, ?_⟩
  constructor
  · intro h
    have localMin : IsLocalMin f 0 := Filter.Eventually.of_forall h
    exact hd.deriv.symm.trans localMin.deriv_eq_zero
  · intro h t
    simpa only [h, zero_mul, add_zero] using support t

/-! The interface is z = 0. The endpoints are (0,0,a) and (d,0,−b),
and (x,y,0) is the crossing. All coordinates have the same length unit.
In the two homogeneous media the speeds are c/n and c/m. -/

def leg (x y h : ℝ) := √(x^2 + y^2 + h^2)

def travel (a b d n m c x y : ℝ) :=
  (n * leg x y a + m * leg (x-d) y b) / c

def variation (a b d n m c x y u v : ℝ) :=
  (n * ((x*u + y*v) / leg x y a) + m * (((x-d)*u + y*v) / leg (x-d) y b)) / c

def Stationary (time : ℝ → ℝ → ℝ) (x y : ℝ) :=
  ∀ u v : ℝ, HasDerivAt (fun t : ℝ => time (x + t*u) (y + t*v)) 0 0

theorem legPositive {h : ℝ} (hh : 0 < h) (x y : ℝ) : 0 < leg x y h := by
  unfold leg
  positivity

theorem legDerivative {h : ℝ} (hh : 0 < h) (x y u v : ℝ) :
    HasDerivAt (fun t : ℝ => leg (x + t*u) (y + t*v) h) ((x*u + y*v) / leg x y h) 0 := by
  have dx : HasDerivAt (fun t : ℝ => x + t*u) u 0 := by
    simpa using (((hasDerivAt_id' (0 : ℝ)).mul_const u).const_add x)
  have dy : HasDerivAt (fun t : ℝ => y + t*v) v 0 := by
    simpa using (((hasDerivAt_id' (0 : ℝ)).mul_const v).const_add y)
  have nz : (x + 0*u)^2 + (y + 0*v)^2 + h^2 ≠ 0 := by positivity
  have der := (((dx.fun_pow 2).add (dy.fun_pow 2)).add_const (h^2)).sqrt nz
  convert der using 1
  · rfl
  · norm_num [leg]
    ring

theorem legSupport {h : ℝ} (hh : 0 < h) (x y u v t : ℝ) :
    leg x y h + ((x*u + y*v) / leg x y h) * t ≤ leg (x + t*u) (y + t*v) h := by
  have hp := legPositive hh x y
  have hq := legPositive hh (x+t*u) (y+t*v)
  have size (z w : ℝ) : leg z w h ^ 2 = z^2 + w^2 + h^2 := sq_sqrt (by positivity)
  have sq : (x^2 + y^2 + h^2 + (x*u + y*v)*t)^2 ≤
      (leg x y h * leg (x+t*u) (y+t*v) h)^2 := by
    rw [mul_pow, size, size]
    nlinarith only [sq_nonneg (h*t*u), sq_nonneg (h*t*v), sq_nonneg (t*(x*v-y*u))]
  have bound := (le_abs_self _).trans (sq_le_sq.mp sq)
  rw [abs_of_pos (mul_pos hp hq)] at bound
  apply (mul_le_mul_iff_right₀ hp).mp
  calc
    _ = leg x y h ^ 2 + (x*u + y*v)*t := by field_simp
    _ ≤ _ := by rw [size]; exact bound

theorem travelLine {a b n m c : ℝ} (ha : 0 < a) (hb : 0 < b)
    (hn : 0 < n) (hm : 0 < m) (hc : 0 < c) (d x y u v : ℝ) :
    let f := fun t : ℝ => travel a b d n m c (x+t*u) (y+t*v)
    (HasDerivAt f 0 0 ↔ variation a b d n m c x y u v = 0) ∧
    ((∀ t, f 0 ≤ f t) ↔ variation a b d n m c x y u v = 0) := by
  intro f
  have along (t : ℝ) : f t =
      (n * leg (x+t*u) (y+t*v) a + m * leg (x-d+t*u) (y+t*v) b) / c := by
    simp only [f, travel, add_sub_right_comm x (t*u) d]
  apply supportingLine
  · have ht := (((legDerivative ha x y u v).const_mul n).add
        ((legDerivative hb (x-d) y u v).const_mul m)).div_const c
    rw [show f = _ from funext along]
    exact ht
  · intro t
    rw [along, along, variation, zero_mul, zero_mul, add_zero, add_zero, add_zero]
    have hl := mul_le_mul_of_nonneg_left (legSupport ha x y u v t) hn.le
    have hr := mul_le_mul_of_nonneg_left (legSupport hb (x-d) y u v t) hm.le
    rw [div_mul_eq_mul_div, ← add_div]
    apply (div_le_div_iff_of_pos_right hc).mpr
    linarith only [hl, hr]

theorem variationSplit (a b d n m c x y u v : ℝ) :
    variation a b d n m c x y u v =
      ((n * (x / leg x y a) - m * ((d-x) / leg (x-d) y b)) * u +
       (n / leg x y a + m / leg (x-d) y b) * y * v) / c := by
  unfold variation
  ring

theorem angleSine {h : ℝ} (hh : 0 < h) (x : ℝ) :
    sin (arctan (x / h)) = x / leg x 0 h := by
  rw [sin_arctan, show 1 + (x / h)^2 = (x^2 + 0^2 + h^2) / h^2 by field_simp; ring,
      sqrt_div (by positivity), sqrt_sq hh.le]
  change x / h / (leg x 0 h / h) = _
  have := legPositive hh x 0
  field_simp

/-- Angles are measured from the normal. Stationarity includes transverse variations,
    so the incidence plane and the refraction law both follow. -/
theorem snell {a b n m c : ℝ} (ha : 0 < a) (hb : 0 < b)
    (hn : 0 < n) (hm : 0 < m) (hc : 0 < c) (d x y : ℝ) :
    Stationary (travel a b d n m c) x y ↔
      y = 0 ∧ n * sin (arctan (x / a)) = m * sin (arctan ((d-x) / b)) := by
  have flip : leg (d-x) 0 b = leg (x-d) 0 b := by rw [leg, leg, sub_sq_comm]
  rw [angleSine ha, angleSine hb, flip]
  constructor
  · intro stationary
    have vertical := (travelLine ha hb hn hm hc d x y 0 1).1.mp (stationary 0 1)
    rw [variationSplit, div_eq_zero_iff] at vertical
    have vanish : (n / leg x y a + m / leg (x-d) y b) * y = 0 := by
      simpa using vertical.resolve_right hc.ne'
    have coeff := add_pos (div_pos hn (legPositive ha x y)) (div_pos hm (legPositive hb (x-d) y))
    have hy := (mul_eq_zero.mp vanish).resolve_left coeff.ne'
    subst y
    have across := (travelLine ha hb hn hm hc d x 0 1 0).1.mp (stationary 1 0)
    rw [variationSplit, div_eq_zero_iff] at across
    exact ⟨rfl, sub_eq_zero.mp (by simpa using across.resolve_right hc.ne')⟩
  · rintro ⟨rfl,eq⟩ u v
    apply (travelLine ha hb hn hm hc d x 0 u v).1.mpr
    simp only [variationSplit, eq, sub_self, zero_mul, mul_zero, add_zero, zero_div]

theorem fastest {a b n m c : ℝ} (ha : 0 < a) (hb : 0 < b)
    (hn : 0 < n) (hm : 0 < m) (hc : 0 < c) (d x y : ℝ) :
    Stationary (travel a b d n m c) x y ↔
      ∀ z w, travel a b d n m c x y ≤ travel a b d n m c z w := by
  constructor
  · intro stationary z w
    have line := travelLine ha hb hn hm hc d x y (z-x) (w-y)
    have best := line.2.mpr (line.1.mp (stationary _ _)) 1
    simpa using best
  · intro best u v
    have line := travelLine ha hb hn hm hc d x y u v
    exact line.1.mpr (line.2.mp fun t => by simpa using best (x+t*u) (y+t*v))

theorem crossingInterval {a b n m c d x y : ℝ} (ha : 0 < a) (hb : 0 < b)
    (hn : 0 < n) (hm : 0 < m) (hc : 0 < c) (hd : 0 ≤ d)
    (stationary : Stationary (travel a b d n m c) x y) : x ∈ Set.Icc 0 d := by
  have eq := ((snell ha hb hn hm hc d x y).mp stationary).2
  rw [angleSine ha, angleSine hb] at eq
  constructor
  · by_contra! hx
    have left := mul_neg_of_pos_of_neg hn (div_neg_of_neg_of_pos hx (legPositive ha x 0))
    have right := mul_pos hm (div_pos (sub_pos.mpr (hx.trans_le hd)) (legPositive hb (d-x) 0))
    exact (left.trans right).ne eq
  · by_contra! hx
    have left := mul_pos hn (div_pos (hd.trans_lt hx) (legPositive ha x 0))
    have right := mul_neg_of_pos_of_neg hm
      (div_neg_of_neg_of_pos (sub_neg.mpr hx) (legPositive hb (d-x) 0))
    exact (right.trans left).ne eq.symm

/-- With refractive indices 4 and 3 the leg lengths are both five, but the angles differ. -/
theorem refractingExample : Stationary (travel 4 3 7 4 3 1) 3 0 := by
  apply (snell (by norm_num) (by norm_num) (by norm_num) (by norm_num) (by norm_num) _ _ _).mpr
  rw [angleSine (by norm_num), angleSine (by norm_num)]
  norm_num [leg]
  ring

theorem uniqueRay {a b n m c d : ℝ} (ha : 0 < a) (hb : 0 < b)
    (hn : 0 < n) (hm : 0 < m) (hc : 0 < c) (hd : 0 ≤ d) :
    ∃! x, Stationary (travel a b d n m c) x 0 := by
  let mismatch := fun x : ℝ => n * sin (arctan (x/a)) - m * sin (arctan ((d-x)/b))
  have mono : StrictMono mismatch := by
    intro x y h
    exact sub_lt_sub (mul_lt_mul_of_pos_left
      (sin_arctan_strictMono (div_lt_div_of_pos_right h ha)) hn)
      (mul_lt_mul_of_pos_left
        (sin_arctan_strictMono (div_lt_div_of_pos_right (sub_lt_sub_left h d) hb)) hm)
  have cont : Continuous mismatch :=
    (continuous_const.mul (continuous_sin.comp
      (continuous_arctan.comp (continuous_id.div_const a)))).sub
    (continuous_const.mul (continuous_sin.comp
      (continuous_arctan.comp ((continuous_const.sub continuous_id).div_const b))))
  have low : mismatch 0 ≤ 0 := by
    simpa [mismatch] using mul_nonneg hm.le (sin_arctan_nonneg.mpr (div_nonneg hd hb.le))
  have high : 0 ≤ mismatch d := by
    simpa [mismatch] using mul_nonneg hn.le (sin_arctan_nonneg.mpr (div_nonneg hd ha.le))
  obtain ⟨x,_,hx⟩ := intermediate_value_Icc hd cont.continuousOn ⟨low, high⟩
  refine ⟨x,(snell ha hb hn hm hc d x 0).mpr ⟨rfl, sub_eq_zero.mp hx⟩,?_⟩
  intro y hy
  apply mono.injective
  rw [hx]
  exact sub_eq_zero.mpr ((snell ha hb hn hm hc d y 0).mp hy).2

/-- A slit along the transverse axis can force a least-time crossing
    at which the free-interface refraction equation fails. -/
theorem slit :
    (∀ y, travel 1 1 1 1 1 1 0 0 ≤ travel 1 1 1 1 1 1 0 y) ∧
    ¬ Stationary (travel 1 1 1 1 1 1) 0 0 := by
  have pos : (0 : ℝ) < 1 := one_pos
  constructor
  · intro y
    have line := travelLine pos pos pos pos pos 1 0 0 0 y
    have best := line.2.mpr (by simp [variation]) 1
    simpa using best
  · intro stationary
    have impossible := ((snell pos pos pos pos pos 1 0 0).mp stationary).2
    have nonzero := sin_arctan_pos.mpr pos
    simp only [one_mul, div_one, arctan_zero, sin_zero, sub_zero] at impossible
    exact nonzero.ne impossible

/-! A strain is a vector in a real space. A bilinear stiffness C has energy
    density C(e,e)/2. No choice of strain coordinates or shear scaling is needed. -/


theorem quadraticGap {f : ℝ → ℝ} {m q : ℝ} (positive : 0 ≤ q)
    (form : ∀ t, f t = f 0 + m*t + q*t^2) (best : ∀ t, f 0 ≤ f t) :
    m = 0 ∧ f 1 = f 0 + q := by
  have slope : HasDerivAt f m 0 := by
    rw [show f = _ from funext form]
    have h := hasDerivAt_id' (0 : ℝ)
    simpa using ((h.const_mul m).const_add (f 0)).fun_add ((h.fun_pow 2).const_mul q)
  have support (t : ℝ) : f 0 + m*t ≤ f t := by
    rw [form t]
    exact le_add_of_nonneg_right (mul_nonneg positive (sq_nonneg t))
  have zero := (supportingLine slope support).2.mp best
  exact ⟨zero, by simpa only [zero, zero_mul, add_zero, one_pow, mul_one] using form 1⟩

variable {V X I : Type*} [AddCommGroup V] [Module ℝ V] [AddCommGroup X] [Module ℝ X]

def energy (C : LinearMap.BilinForm ℝ X) (x : X) := C x x / 2

theorem increment (C : LinearMap.BilinForm ℝ X) (x z : X) (t : ℝ) :
    energy C (x + t • z) =
      energy C x + ((C x z + C z x) / 2)*t + energy C z*t^2 := by
  simp only [energy, map_add, map_smul, LinearMap.add_apply, LinearMap.smul_apply, smul_eq_mul]
  ring

/-- The effective quadratic form gives the attained minimum at each macroscopic strain. -/
def Effective (bulk : LinearMap.BilinForm ℝ X) (A : V → Set X) (effective : LinearMap.BilinForm ℝ V) :=
  ∀ e, ∃ x ∈ A e, energy effective e = energy bulk x ∧
    ∀ y ∈ A e, energy bulk x ≤ energy bulk y

/-- The entire excess over the minimum is the energy of the difference field. -/
theorem energyGap {C : LinearMap.BilinForm ℝ X} (positive : ∀ z, 0 ≤ C z z)
    {A : Set X} {x y : X} (best : ∀ v ∈ A, energy C x ≤ energy C v)
    (line : ∀ t : ℝ, x + t • (y-x) ∈ A) :
    energy C y = energy C x + energy C (y-x) := by
  let f := fun t : ℝ => energy C (x + t • (y-x))
  have origin : f 0 = energy C x := by simp [f]
  have form (t : ℝ) : f t = f 0 + ((C x (y-x) + C (y-x) x)/2)*t + energy C (y-x)*t^2 := by
    rw [origin]
    exact increment _ _ _ _
  have q : 0 ≤ energy C (y-x) := div_nonneg (positive _) (by norm_num)
  have h := quadraticGap q form (fun t => origin.trans_le (best _ (line t)))
  simpa [f] using h.2

/-- Fluctuations obey the linear compatibility and boundary restrictions in K. -/
def admissible (avg : X →ₗ[ℝ] V) (lift : V → X) (K : Submodule ℝ X) (e : V) :=
  {x | avg x = e ∧ x - lift e ∈ K}

theorem toUniform (avg : X →ₗ[ℝ] V) (lift : V → X) (K : Submodule ℝ X)
    {e : V} (uniform : avg (lift e) = e) {x : X} (allowed : x ∈ admissible avg lift K e) (t : ℝ) :
    x + t • (lift e - x) ∈ admissible avg lift K e := by
  refine ⟨?_,?_⟩
  · rw [map_add, map_smul, map_sub, uniform, allowed.1, sub_self, smul_zero, add_zero]
  · rw [add_sub_right_comm]
    have q := K.neg_mem allowed.2
    rw [neg_sub] at q
    exact K.add_mem allowed.2 (K.smul_mem t q)

variable [Fintype I]

def average (w : I → ℝ) : (I → V) →ₗ[ℝ] V :=
  ∑ i, w i • LinearMap.proj i

def mixture (w : I → ℝ) (C : I → LinearMap.BilinForm ℝ V) : LinearMap.BilinForm ℝ (I → V) :=
  ∑ i, w i • (C i).compl₁₂ (LinearMap.proj i) (LinearMap.proj i)

theorem mixtureApply (w : I → ℝ) (C : I → LinearMap.BilinForm ℝ V) (x y : I → V) :
    mixture w C x y = ∑ i, w i * C i (x i) (y i) := by
  simp only [mixture, LinearMap.sum_apply, LinearMap.smul_apply, LinearMap.compl₁₂_apply,
    LinearMap.proj_apply, smul_eq_mul]

theorem averageConstant {w : I → ℝ} (normalized : ∑ i, w i = 1) (e : V) :
    average w (fun _ => e) = e := by
  simp only [average, LinearMap.sum_apply, LinearMap.smul_apply, LinearMap.proj_apply,
    ← Finset.sum_smul, normalized, one_smul]

theorem mixturePositive {w : I → ℝ} {C : I → LinearMap.BilinForm ℝ V}
    (volume : ∀ i, 0 ≤ w i) (stable : ∀ i v, 0 ≤ C i v v) (x : I → V) :
    0 ≤ mixture w C x x := by
  rw [mixtureApply]
  exact Finset.sum_nonneg fun i _ => mul_nonneg (volume i) (stable i _)

/-- The Voigt bound is an order on quadratic forms, tested on every macroscopic strain. -/
theorem voigt {w : I → ℝ} {C : I → LinearMap.BilinForm ℝ V} {effective : LinearMap.BilinForm ℝ V}
    (volume : ∀ i, 0 ≤ w i) (normalized : ∑ i, w i = 1)
    (stable : ∀ i v, 0 ≤ C i v v) (K : Submodule ℝ (I → V))
    (minimum : Effective (mixture w C) (admissible (average w) (fun e _ => e) K) effective) (e : V) :
    effective e e ≤ ∑ i, w i * C i e e := by
  obtain ⟨x,ok,value,best⟩ := minimum e
  have pos := mixturePositive volume stable
  have line := toUniform _ _ _ (averageConstant normalized e) ok
  have gap := energyGap pos best line
  have remainder := pos ((fun _ => e) - x)
  unfold energy at value gap
  rw [mixtureApply _ _ (fun _ => e)] at gap
  linarith only [value, gap, remainder]

/-! With volume normalized to a probability measure, the comparison also works
    for a continuum and an unattained infimum. Both strain and energy must be
    integrable. No derivative is moved through an integral. -/

open MeasureTheory

variable {Ω E : Type*} [MeasurableSpace Ω] [NormedAddCommGroup E] [NormedSpace ℝ E]

def volumeAdmissible (μ : Measure Ω) (C : Ω → LinearMap.BilinForm ℝ E)
    (K : Submodule ℝ (Ω → E)) (e : E) :=
  {u : Ω → E | Integrable u μ ∧ (∫ i, u i ∂μ) = e ∧
    u - (fun _ => e) ∈ K ∧ Integrable (fun i => C i (u i) (u i)) μ}

def volumeEnergy (μ : Measure Ω) (C : Ω → LinearMap.BilinForm ℝ E) (u : Ω → E) :=
  (∫ i, C i (u i) (u i) ∂μ) / 2

theorem volumeVoigt [CompleteSpace E] (μ : Measure Ω) [IsProbabilityMeasure μ]
    (C : Ω → LinearMap.BilinForm ℝ E) (effective : LinearMap.BilinForm ℝ E)
    (K : Submodule ℝ (Ω → E)) (finite : ∀ e, Integrable (fun i => C i e e) μ)
    (principle : ∀ e, IsGLB (volumeEnergy μ C '' volumeAdmissible μ C K e) (energy effective e))
    (e : E) : effective e e ≤ ∫ i, C i e e ∂μ := by
  have allowed : (fun _ => e) ∈ volumeAdmissible μ C K e := by
    refine ⟨integrable_const _,?_,?_,finite e⟩
    · rw [integral_const, probReal_univ, one_smul]
    · rw [sub_self]
      exact K.zero_mem
  have bound : energy effective e ≤ volumeEnergy μ C (fun _ => e) :=
    (principle e).1 ⟨_,allowed,rfl⟩
  exact (div_le_div_iff_of_pos_right (by norm_num : (0 : ℝ) < 2)).mp bound

/-! Two cells of equal volume. Axial strains are dimensionless real numbers. -/

def half (_ : Bool) : ℝ := 1/2
def axial (k : ℝ) : LinearMap.BilinForm ℝ ℝ := k • LinearMap.mul ℝ ℝ
def phases (i : Bool) := axial (if i then 3 else 1)

theorem meanPair (x : Bool → ℝ) : average half x = (x true + x false)/2 := by
  simp only [average, Fintype.sum_bool, LinearMap.add_apply, LinearMap.smul_apply,
    LinearMap.proj_apply, smul_eq_mul, half]
  ring

theorem pairEnergy (k : Bool → ℝ) (x : Bool → ℝ) :
    energy (mixture half (fun i => axial (k i))) x =
      (k true * x true ^ 2 + k false * x false ^ 2) / 4 := by
  simp only [energy, mixtureApply, Fintype.sum_bool, half, axial, LinearMap.smul_apply,
    smul_eq_mul, LinearMap.mul_apply']
  ring

/-- With stiffnesses one and three and free fluctuations, the effective
    stiffness is three halves, strictly below the Voigt value of two. -/
theorem seriesResponse :
    Effective (mixture half phases) (admissible (average half) (fun e _ => e) ⊤) (axial (3/2)) := by
  intro e
  let x := fun i : Bool => if i then e/2 else 3*e/2
  refine ⟨x,⟨?_,Submodule.mem_top⟩,?_,?_⟩
  · rw [meanPair]
    simp only [x, Bool.false_eq_true, ↓reduceIte]
    ring
  · unfold phases
    rw [pairEnergy]
    simp [energy, axial, x]
    ring
  · intro y allowed
    have load := allowed.1
    rw [meanPair] at load
    have second : y false = 2*e - y true := by linarith
    unfold phases
    rw [pairEnergy, pairEnergy, second]
    simp only [x, Bool.false_eq_true, ↓reduceIte]
    nlinarith only [sq_nonneg (y true - e/2)]

theorem seriesVoigt :
    axial (3/2) 1 1 < ∑ i, half i * phases i 1 1 := by
  refine lt_of_le_of_ne ?_ (by norm_num [Fintype.sum_bool, half, phases, axial])
  apply voigt (fun _ => by norm_num [half]) (by norm_num [Fintype.sum_bool, half]) _ ⊤ seriesResponse
  intro i v
  cases i <;> simp [phases, axial] <;> nlinarith [sq_nonneg v]

/-- Clamping one cell preserves the average condition, but excludes the uniform
    trial at nonzero load. The remaining cell must carry twice the strain. -/
def clamped (e : ℝ) := {x : Bool → ℝ | average half x = e ∧ x false = 0}

theorem clampedResponse :
    Effective (mixture half (fun _ => axial 1)) clamped (axial 2) := by
  intro e
  let x := fun i : Bool => if i then 2*e else 0
  refine ⟨x,⟨?_,rfl⟩,?_,?_⟩
  · rw [meanPair]
    simp [x]
  · rw [pairEnergy (fun _ => 1)]
    simp [energy, axial, x]
    ring
  · intro y allowed
    have load := allowed.1
    rw [meanPair, allowed.2] at load
    have hy : y true = 2*e := by linarith
    have eq : y = x := by
      funext i
      cases i
      · exact allowed.2
      · exact hy
    rw [eq]

theorem boundaryFailure :
    Effective (mixture half (fun _ => axial 1)) clamped (axial 2) ∧
    (fun _ : Bool => (1 : ℝ)) ∉ clamped 1 ∧
    (∑ i, half i * axial 1 1 1) < axial 2 1 1 := by
  refine ⟨clampedResponse, fun h => one_ne_zero h.2, ?_⟩
  norm_num [Fintype.sum_bool, half, axial]

end
end NyeStack.Principles
```
