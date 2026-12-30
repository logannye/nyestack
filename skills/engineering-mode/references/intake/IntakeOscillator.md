# IntakeOscillator

```lean
import Physlib.QuantumMechanics.HarmonicOscillator.OneDimension.Completeness
import Oscillator
import Mathlib.Tactic.FieldSimp
import Mathlib.Analysis.Fourier.LpSpace
import Mathlib.Analysis.Distribution.AEEqOfIntegralContDiff

/-!
# Real Hermite completeness from the complex oscillator

The comparison uses Lebesgue measure, angular frequency in the physical
model and units of ℏω for the dimensionless real operator. The scale
changes both the polynomial argument and its Gaussian envelope.
-/

namespace NyeStack.Intake.Modes
noncomputable section
open MeasureTheory
section Transforms
open SchwartzMap FourierTransform

variable {E F : Type*}
  [NormedAddCommGroup E] [InnerProductSpace ℝ E] [FiniteDimensional ℝ E]
  [MeasurableSpace E] [BorelSpace E]
  [NormedAddCommGroup F] [InnerProductSpace ℂ F] [CompleteSpace F]

/-- The integral and Hilbert-space transforms coincide almost everywhere.
Both use Euclidean volume and Mathlib's Fourier character. -/
theorem integralFourier {f : E → F} (h₁ : Integrable f) (h₂ : MemLp f 2 volume) :
    𝓕 f =ᵐ[volume] (𝓕 (h₂.toLp f) : Lp F 2 volume) := by
  have cont : Continuous (𝓕 f) :=
    VectorFourier.fourierIntegral_continuous (L := innerₗ E)
      Real.continuous_fourierChar continuous_inner h₁
  let y := h₂.toLp f
  have test (φ : 𝓢(E, ℂ)) :
      (∫ x, φ x • 𝓕 f x) = ∫ x, φ x • (𝓕 y) x := by
    calc
      _ = ∫ x, (𝓕 φ) x • f x := by
        simpa using! (VectorFourier.integral_fourierIntegral_smul_eq_flip
          (L := innerₗ E) Real.continuous_fourierChar continuous_inner φ.integrable h₁).symm
      _ = ∫ x, (𝓕 φ) x • y x := by
        apply integral_congr_ae
        filter_upwards [h₂.coeFn_toLp] with x hx
        exact congrArg ((𝓕 φ) x • ·) hx.symm
      _ = 𝓕 (y : 𝓢'(E, F)) φ := by
        rw [TemperedDistribution.fourier_apply, Lp.toTemperedDistribution_apply]
      _ = _ := by
        rw [Lp.fourier_toTemperedDistribution_eq]
        exact Lp.toTemperedDistribution_apply _ φ
  apply ae_eq_of_integral_contDiff_smul_eq cont.locallyIntegrable
    ((Lp.memLp (𝓕 y)).locallyIntegrable (by norm_num))
  intro g hg hc
  have hs : HasCompactSupport (Complex.ofRealCLM ∘ g) := hc.comp_left rfl
  have hd := Complex.ofRealCLM.contDiff.comp hg
  simpa using test (hs.toSchwartzMap hd)

/-- Plancherel in the integral convention, retaining the L¹ premise. -/
theorem integralNorm {f : E → F} (h₁ : Integrable f) (h₂ : MemLp f 2 volume) :
    eLpNorm (𝓕 f) 2 volume = eLpNorm f 2 volume := by
  rw [eLpNorm_congr_ae (integralFourier h₁ h₂), ← Lp.eNorm_def,
    ← Lp.eNorm_toLp h₂, eNorm_eq_iff_norm_eq,
    Lp.norm_fourier_eq]

end Transforms
abbrev RealStates := Lp ℝ 2 (volume : Measure ℝ)
abbrev ComplexStates := Lp ℂ 2 (volume : Measure ℝ)

/-- The real-part map acts on almost-everywhere classes. -/
def project : ComplexStates →L[ℝ] RealStates :=
  Complex.reCLM.compLpL 2 volume

theorem projectOnto (f : RealStates) : ∃ g, project g = f := by
  refine ⟨Complex.ofRealCLM.compLpL 2 volume f, ?_⟩
  apply Lp.ext
  filter_upwards [Complex.reCLM.coeFn_compLpL (Complex.ofRealCLM.compLpL 2 volume f),
    Complex.ofRealCLM.coeFn_compLpL f] with x h₁ h₂
  exact h₁.trans (by rw [h₂]; rfl)

/-- A complex spanning family consisting of complex multiples of real modes
gives a real spanning family. The relation is required on representatives
only almost everywhere. -/
theorem projectDense {ι : Type*} (R : ι → RealStates) (C : ι → ComplexStates)
    (matchMode : ∀ i, ∃ a : ℂ, (C i : ℝ → ℂ) =ᵐ[volume] fun x => a * ((R i x : ℝ) : ℂ))
    (complete : (Submodule.span ℂ (Set.range C)).topologicalClosure = ⊤) :
    (Submodule.span ℝ (Set.range R)).topologicalClosure = ⊤ := by
  let T := Submodule.span ℝ (Set.range R)
  have generator (i : ι) (c : ℂ) : project (c • C i) ∈ T := by
    obtain ⟨a, ha⟩ := matchMode i
    have eq : project (c • C i) = (c*a).re • R i := by
      apply Lp.ext
      filter_upwards [Complex.reCLM.coeFn_compLpL (c • C i), Lp.coeFn_smul c (C i), ha,
        Lp.coeFn_smul (c*a).re (R i)] with x h₁ h₂ h₃ h₄
      refine h₁.trans (Eq.trans ?_ h₄.symm)
      simp [h₂, h₃, ← mul_assoc]
    rw [eq]
    exact T.smul_mem _ (Submodule.subset_span ⟨i, rfl⟩)
  have all (g : ComplexStates) (hg : g ∈ Submodule.span ℂ (Set.range C)) :
      ∀ c : ℂ, project (c • g) ∈ T := by
    induction hg using Submodule.span_induction with
    | mem v hv =>
      obtain ⟨i, rfl⟩ := hv
      exact generator i
    | zero => intro c; simp
    | add x y _ _ hx hy =>
      intro c
      rw [smul_add, map_add]
      exact T.add_mem (hx c) (hy c)
    | smul a x _ hx =>
      intro c
      rw [smul_smul]
      exact hx _
  have image : (Submodule.span ℂ (Set.range C) : Set ComplexStates) ⊆
      project ⁻¹' (T.topologicalClosure : Set RealStates) := by
    intro g hg
    exact T.le_topologicalClosure (show project g ∈ T by simpa using all g hg 1)
  have cl := closure_minimal image (T.isClosed_topologicalClosure.preimage project.continuous)
  apply top_unique
  intro f _
  obtain ⟨g, rfl⟩ := projectOnto f
  exact cl (show g ∈ (Submodule.span ℂ (Set.range C)).topologicalClosure by
    rw [complete]
    exact Submodule.mem_top)

open Polynomial

theorem rescale (H : ℕ → ℝ → ℝ) (zero : ∀ x, H 0 x = 1)
    (one : ∀ x, H 1 x = 2*x)
    (next : ∀ n x, H (n+1) x = 2*x*H n x - 2*n*H (n-1) x)
    (n : ℕ) (x : ℝ) :
    H n x = (Real.sqrt 2)^n * aeval (Real.sqrt 2*x) (hermite n) := by
  have hs := Real.sq_sqrt (show (0:ℝ) ≤ 2 by norm_num)
  induction n using Nat.twoStepInduction with
  | zero => simp [zero]
  | one =>
    rw [one, hermite_one, aeval_X, pow_one, ← mul_assoc, ← pow_two, hs]
  | more n h₀ h₁ =>
    rw [next (n+1), Nat.add_sub_cancel, h₀, h₁, hermite_add_two, pow_add _ n 2,
      hs, pow_succ]
    simp only [map_sub, map_mul, map_add, map_one, map_natCast, aeval_X, Nat.cast_add,
      Nat.cast_one]
    ring

theorem stateConversion (r : ℝ) (hr : 0 < r) (x : ℝ) (n : ℕ)
    (v : ℝ) (hv : v = (Real.sqrt 2)^n * aeval (Real.sqrt 2 * (x / r)) (hermite n)) :
    v * Real.exp (-x^2 / (2*r^2)) =
      (Real.sqrt 2)^n * Oscillator.state n (Real.sqrt 2 * (x / r)) := by
  have ex : -((Real.sqrt 2 * (x/r))^2 / 4) = -x^2 / (2*r^2) := by
    rw [mul_pow, Real.sq_sqrt (by norm_num)]
    field_simp
    ring
  rw [Oscillator.state, Oscillator.gaussian, ex, hv, mul_assoc]

def amplitude (r : ℝ) (n : ℕ) : ℝ :=
  (1 / Real.sqrt (2^n * (n.factorial : ℝ)) * (1 / Real.sqrt (Real.sqrt Real.pi * r))) *
    (Real.sqrt 2)^n

theorem amplitude_pos (r : ℝ) (hr : 0 < r) (n : ℕ) : 0 < amplitude r n := by
  have hf := Nat.factorial_pos n
  unfold amplitude
  positivity

theorem ratio (x : ℝ) : Real.sqrt 2 * (x / Real.sqrt 2) = x := by
  exact mul_div_cancel₀ x (by positivity)

open QuantumMechanics.OneDimension

/-- The two Hermite conventions differ by a dilation and a nonzero
scalar, with the same dilation throughout the family. -/
theorem hermiteScale (n : ℕ) (x : ℝ) :
    physHermite n x = (Real.sqrt 2)^n * aeval (Real.sqrt 2*x) (hermite n) := by
  apply rescale (fun k t => physHermite k t)
  · intro t
    exact congrFun physHermite_zero_coe t
  · intro t
    change aeval t (physHermite 1) = _
    rw [physHermite_one, map_mul, map_ofNat, aeval_X]
  · exact physHermite_succ_apply'

/-- At level two, changing only the normalization fails at x = 1. -/
theorem wrongScale :
    ¬ ∃ a : ℝ, ∀ x : ℝ, physHermite 2 x = a * aeval x (hermite 2) := by
  rintro ⟨a, h⟩
  have z := h 1
  have p : physHermite 2 (1 : ℝ) = 2 := by
    rw [show (2 : ℕ) = 1 + 1 by rfl, physHermite_succ_apply']
    norm_num [Polynomial.realEval, map_ofNat]
  have q : aeval (1 : ℝ) (hermite 2) = 0 := by
    rw [show (2 : ℕ) = 0 + 2 by rfl, hermite_add_two]
    norm_num
  rw [p, q, mul_zero] at z
  norm_num at z

/-- A Physlib mode is a normalized complexification of the corresponding
real mode in the coordinate √2 x / ξ. -/
theorem converted (Q : HarmonicOscillator) (n : ℕ) (x : ℝ) :
    Q.eigenfunction n x = (amplitude Q.ξ n : ℂ) *
      (Oscillator.state n (Real.sqrt 2 * (x / Q.ξ)) : ℂ) := by
  rw [Q.eigenfunction_eq]
  simp only [stateConversion Q.ξ Q.ξ_pos x n _ (hermiteScale n (x / Q.ξ)), amplitude]
  push_cast
  ring

def physical (Q : HarmonicOscillator) (n : ℕ) : ComplexStates :=
  QuantumMechanics.OneDimension.HilbertSpace.mk (Q.eigenfunction_memHS n)

theorem physicalComplete (Q : HarmonicOscillator) :
    (Submodule.span ℂ (Set.range (physical Q))).topologicalClosure = ⊤ :=
  Q.eigenfunction_completeness (fun {_} h₁ h₂ => integralNorm h₁ h₂)

/-- Recover unnormalized real states in the physical coordinate. -/
def scaled (Q : HarmonicOscillator) (n : ℕ) : RealStates :=
  (amplitude Q.ξ n)⁻¹ • project (physical Q n)

theorem scaledAE (Q : HarmonicOscillator) (n : ℕ) :
    (scaled Q n : ℝ → ℝ) =ᵐ[volume]
      fun x => Oscillator.state n (Real.sqrt 2 * (x / Q.ξ)) := by
  filter_upwards [Lp.coeFn_smul (amplitude Q.ξ n)⁻¹ (project (physical Q n)),
    Complex.reCLM.coeFn_compLpL (physical Q n),
    HilbertSpace.coe_mk_ae (Q.eigenfunction_memHS n)] with x h₁ h₂ h₃
  change physical Q n x = Q.eigenfunction n x at h₃
  change project (physical Q n) x = (physical Q n x).re at h₂
  refine h₁.trans ?_
  simp [Pi.smul_apply, h₂, h₃, converted, (amplitude_pos Q.ξ Q.ξ_pos n).ne']

theorem scaledComplete (Q : HarmonicOscillator) :
    (Submodule.span ℝ (Set.range (scaled Q))).topologicalClosure = ⊤ := by
  refine projectDense _ (physical Q) ?_ (physicalComplete Q)
  intro n
  refine ⟨amplitude Q.ξ n, ?_⟩
  filter_upwards [scaledAE Q n, HilbertSpace.coe_mk_ae (Q.eigenfunction_memHS n)]
    with x hx hp
  exact hp.trans (by rw [converted, hx])

/-- Choose parameters realizing any strictly positive length scale.
Planck's constant is the fixed positive value in Physlib. -/
theorem realizeLength (r : ℝ) (hr : 0 < r) : ∃ Q : HarmonicOscillator, Q.ξ = r := by
  let Q : HarmonicOscillator :=
    ⟨(Constants.ℏ : ℝ) / r^2, 1, one_pos, div_pos Constants.ℏ_pos (by positivity)⟩
  refine ⟨Q, ?_⟩
  change Real.sqrt ((Constants.ℏ : ℝ) / ((Constants.ℏ : ℝ) / r^2 * 1)) = r
  rw [mul_one, div_div_cancel₀ Constants.ℏ_ne_zero, Real.sqrt_sq hr.le]

/-- Dense real span of NyeStack's Hermite states. This makes no claim
of closedness or self-adjointness for the differential operator. -/
theorem levelsComplete :
    (Submodule.span ℝ (Set.range Oscillator.level)).topologicalClosure = ⊤ := by
  obtain ⟨Q, hQ⟩ := realizeLength (Real.sqrt 2) (by positivity)
  have same : scaled Q = Oscillator.level := by
    funext n
    apply Lp.ext
    exact (scaledAE Q n).trans (by
      simp only [hQ, ratio]
      exact (Oscillator.square n).coeFn_toLp.symm)
  rw [← same]
  exact scaledComplete Q

/-- Nonzero eigenvectors of the real differential graph, at the
specified energies, have dense linear span. -/
theorem graphComplete :
    (Submodule.span ℝ {u : RealStates | u ≠ 0 ∧
      ∃ n : ℕ, Oscillator.Graph u ((n + (1 : ℝ)/2) • u)}).topologicalClosure = ⊤ := by
  apply top_unique
  rw [← levelsComplete]
  apply Submodule.topologicalClosure_mono
  apply Submodule.span_mono
  rintro _ ⟨n, rfl⟩
  exact ⟨Oscillator.genuine n, n, Oscillator.finiteEnergy n⟩

/-- Transfer orthonormality when every complex mode has a real-valued
representative almost everywhere. -/
theorem realOrthonormal {ι : Type*} (R : ι → RealStates) (C : ι → ComplexStates)
    (matchMode : ∀ i, (C i : ℝ → ℂ) =ᵐ[volume] fun x => ((R i x : ℝ) : ℂ))
    (ortho : Orthonormal ℂ C) : Orthonormal ℝ R := by
  classical
  rw [orthonormal_iff_ite]
  intro i j
  have eq : (inner ℝ (R i) (R j) : ℂ) = inner ℂ (C i) (C j) := by
    rw [L2.inner_def, L2.inner_def, ← integral_complex_ofReal]
    apply integral_congr_ae
    filter_upwards [matchMode i, matchMode j] with x hi hj
    rw [hi, hj, Real.inner_apply, RCLike.inner_apply']
    simp
  apply Complex.ofReal_injective
  rw [eq, orthonormal_iff_ite.mp ortho]
  split <;> simp

/-- NyeStack's modes with unit real L² norm. -/
def unitMode (n : ℕ) : RealStates :=
  amplitude (Real.sqrt 2) n • Oscillator.level n

theorem unitCorrespondence :
    ∃ Q : QuantumMechanics.OneDimension.HarmonicOscillator, Q.ξ = Real.sqrt 2 ∧
      ∀ n, (physical Q n : ℝ → ℂ) =ᵐ[volume] fun x => ((unitMode n x : ℝ) : ℂ) := by
  obtain ⟨Q, hQ⟩ := realizeLength (Real.sqrt 2) (by positivity)
  refine ⟨Q, hQ, fun n => ?_⟩
  filter_upwards [HilbertSpace.coe_mk_ae (Q.eigenfunction_memHS n),
    Lp.coeFn_smul (amplitude (Real.sqrt 2) n) (Oscillator.level n),
    (Oscillator.square n).coeFn_toLp] with x hq hs hl
  refine hq.trans ?_
  rw [converted, hQ, ratio, unitMode, hs]
  simp [Oscillator.level, hl]

theorem orthonormal : Orthonormal ℝ unitMode := by
  obtain ⟨Q, _, hQ⟩ := unitCorrespondence
  exact realOrthonormal _ (physical Q) hQ Q.eigenfunction_orthonormal

theorem unitComplete :
    (Submodule.span ℝ (Set.range unitMode)).topologicalClosure = ⊤ := by
  obtain ⟨Q, _, hQ⟩ := unitCorrespondence
  refine projectDense _ (physical Q) ?_ (physicalComplete Q)
  exact fun i => ⟨1, by simpa using hQ i⟩

def basis : HilbertBasis ℕ ℝ RealStates :=
  HilbertBasis.mk orthonormal unitComplete.ge

/-- The expansion converges in L². No pointwise convergence is asserted. -/
theorem reconstruction (f : RealStates) :
    HasSum (fun n => inner ℝ (unitMode n) f • unitMode n) f := by
  simpa only [HilbertBasis.repr_apply_apply, basis, HilbertBasis.coe_mk] using basis.hasSum_repr f

end
end NyeStack.Intake.Modes
```
