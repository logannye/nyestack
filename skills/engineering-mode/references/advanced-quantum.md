# Norm, trace and positivity

Bounded Hermitian evolution with ℏ set to one and differentiable trajectories. Trace preservation requires fewer assumptions than physical Lindblad evolution. Kraus operations use an explicit auxiliary space as the first tensor factor.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Mathlib.Analysis.InnerProductSpace.Calculus
import Mathlib.Analysis.InnerProductSpace.Adjoint
import Mathlib.Analysis.Calculus.MeanValue
import Mathlib.LinearAlgebra.Matrix.Kronecker
import Mathlib.LinearAlgebra.Matrix.PosDef
import Mathlib.LinearAlgebra.Matrix.Trace
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Linarith

/-! Time is real. Units set ℏ to one. The norm, trace and positivity
    arguments each expose exactly which property of the dynamics is used. -/
namespace NyeStack.Quantum
open Matrix
open scoped ComplexOrder Kronecker InnerProductSpace
noncomputable section

theorem constant {f : ℝ → ℂ} (h : ∀ t, HasDerivAt f 0 t) (t s : ℝ) : f t = f s :=
  is_const_of_deriv_eq_zero (fun u => (h u).differentiableAt) (fun u => (h u).deriv) t s

theorem schrodinger {H : Type*} [NormedAddCommGroup H] [InnerProductSpace ℂ H]
    [CompleteSpace H] (A : ℝ → H →L[ℂ] H) (ψ : ℝ → H)
    (ham : ∀ t, IsSelfAdjoint (A t))
    (ode : ∀ t, HasDerivAt ψ ((-Complex.I) • A t (ψ t)) t)
    (t s : ℝ) : ‖ψ t‖ = ‖ψ s‖ := by
  have d (u : ℝ) : HasDerivAt (fun r => inner ℂ (ψ r) (ψ r)) 0 u := by
    have pair := HasDerivAt.inner ℂ (ode u) (ode u)
    have sym : inner ℂ (A u (ψ u)) (ψ u) = inner ℂ (ψ u) (A u (ψ u)) :=
      (ham u).isSymmetric _ _
    rw [inner_smul_left,inner_smul_right,sym] at pair
    simpa using pair
  have e := constant d t s
  rw [inner_self_eq_norm_sq_to_K,inner_self_eq_norm_sq_to_K] at e
  have a : ‖ψ t‖^2 = ‖ψ s‖^2 := by exact_mod_cast e
  nlinarith [norm_nonneg (ψ t),norm_nonneg (ψ s)]

variable {N J : Type*} [Fintype N] [Fintype J]

def dissipator (L ρ : Matrix N N ℂ) :=
  L * ρ * Lᴴ - (1/2 : ℂ) • (Lᴴ * L * ρ + ρ * (Lᴴ * L))

def generator (A : Matrix N N ℂ) (L : J → Matrix N N ℂ) (ρ : Matrix N N ℂ) :=
  (-Complex.I) • (A * ρ - ρ * A) + ∑ j, dissipator (L j) ρ

theorem traceLoss (L ρ : Matrix N N ℂ) : (dissipator L ρ).trace = 0 := by
  rw [dissipator,trace_sub,trace_smul,trace_add,trace_mul_cycle,trace_mul_comm ρ]
  simp only [smul_eq_mul]
  ring

/-- A stronger algebraic statement. Rates may be absorbed in the jumps.
    Tracelessness alone never certifies a physical generator. -/
theorem traceGenerator (A : Matrix N N ℂ) (L : J → Matrix N N ℂ) (ρ : Matrix N N ℂ) :
    (generator A L ρ).trace = 0 := by
  rw [generator,trace_add,trace_smul,trace_sub,trace_mul_comm A,trace_sum]
  simp [traceLoss]

theorem lindblad (A : ℝ → Matrix N N ℂ) (L : ℝ → J → Matrix N N ℂ)
    (ρ : ℝ → Matrix N N ℂ)
    (ode : ∀ t i j, HasDerivAt (fun s => ρ s i j) (generator (A t) (L t) (ρ t) i j) t)
    (t s : ℝ) : (ρ t).trace = (ρ s).trace := by
  apply constant (f := fun u => (ρ u).trace)
  intro u
  rw [← traceGenerator (A u) (L u) (ρ u)]
  exact HasDerivAt.fun_sum (u := Finset.univ)
    (A := fun i s => ρ s i i) (A' := fun i => generator (A u) (L u) (ρ u) i i)
    (fun i _ => ode u i i)

theorem constantOn {I : Set ℝ} (hI : Convex ℝ I) {f : ℝ → ℂ}
    (h : ∀ t ∈ I, HasDerivWithinAt f 0 I t) {t s : ℝ} (ht : t ∈ I) (hs : s ∈ I) :
    f t = f s := by
  have b := hI.norm_image_sub_le_of_norm_hasDerivWithin_le
    (f' := fun _ => (0 : ℂ)) (C := 0) h (by simp) hs ht
  simpa [sub_eq_zero] using b

theorem schrodingerOn {H : Type*} [NormedAddCommGroup H] [InnerProductSpace ℂ H]
    [CompleteSpace H] {I : Set ℝ} (hI : Convex ℝ I) (A : ℝ → H →L[ℂ] H) (ψ : ℝ → H)
    (ham : ∀ t ∈ I, IsSelfAdjoint (A t))
    (ode : ∀ t ∈ I, HasDerivWithinAt ψ ((-Complex.I) • A t (ψ t)) I t)
    {t s : ℝ} (ht : t ∈ I) (hs : s ∈ I) : ‖ψ t‖ = ‖ψ s‖ := by
  have d (u : ℝ) (hu : u ∈ I) :
      HasDerivWithinAt (fun r => inner ℂ (ψ r) (ψ r)) 0 I u := by
    have pair := HasDerivWithinAt.inner ℂ (ode u hu) (ode u hu)
    have sym : inner ℂ (A u (ψ u)) (ψ u) = inner ℂ (ψ u) (A u (ψ u)) :=
      (ham u hu).isSymmetric _ _
    rw [inner_smul_left,inner_smul_right,sym] at pair
    simpa using pair
  have e := constantOn hI d ht hs
  rw [inner_self_eq_norm_sq_to_K,inner_self_eq_norm_sq_to_K] at e
  have a : ‖ψ t‖^2 = ‖ψ s‖^2 := by exact_mod_cast e
  nlinarith [norm_nonneg (ψ t),norm_nonneg (ψ s)]

theorem lindbladOn {I : Set ℝ} (hI : Convex ℝ I)
    (A : ℝ → Matrix N N ℂ) (L : ℝ → J → Matrix N N ℂ) (ρ : ℝ → Matrix N N ℂ)
    (ode : ∀ t ∈ I, ∀ i j,
      HasDerivWithinAt (fun s => ρ s i j) (generator (A t) (L t) (ρ t) i j) I t)
    {t s : ℝ} (ht : t ∈ I) (hs : s ∈ I) : (ρ t).trace = (ρ s).trace := by
  refine constantOn hI (f := fun u => (ρ u).trace) ?_ ht hs
  intro u hu
  rw [← traceGenerator (A u) (L u) (ρ u)]
  exact HasDerivWithinAt.fun_sum (u := Finset.univ)
    (A := fun i s => ρ s i i) (A' := fun i => generator (A u) (L u) (ρ u) i i)
    (fun i _ => ode u hu i i)

theorem normalizedForward (A : ℝ → Matrix N N ℂ) (L : ℝ → J → Matrix N N ℂ)
    (ρ : ℝ → Matrix N N ℂ) (initial : (ρ 0).trace = 1)
    (ode : ∀ t ≥ 0, ∀ i j, HasDerivWithinAt (fun s => ρ s i j)
      (generator (A t) (L t) (ρ t) i j) (Set.Ici 0) t)
    {t : ℝ} (ht : 0 ≤ t) : (ρ t).trace = 1 :=
  (lindbladOn (convex_Ici 0) A L ρ ode ht (show (0 : ℝ) ∈ Set.Ici 0 from Set.mem_Ici.mpr le_rfl)).trans initial

theorem twoSamples : ∃ f : ℝ → ℂ, (∀ t ∈ ({0,1} : Set ℝ),
    HasDerivWithinAt f 0 {0,1} t) ∧ f 0 ≠ f 1 := by
  refine ⟨fun t => if t < 1/2 then 0 else 1, ?_, by norm_num⟩
  intro t ht
  simp only [Set.mem_insert_iff,Set.mem_singleton_iff] at ht
  rcases ht with rfl | rfl
  · apply HasDerivAt.hasDerivWithinAt
    refine (hasDerivAt_const (0 : ℝ) (0 : ℂ)).congr_of_eventuallyEq ?_
    filter_upwards [gt_mem_nhds (show (0 : ℝ) < 1/2 by norm_num)] with u hu
    exact ite_eq_left hu
  · apply HasDerivAt.hasDerivWithinAt
    refine (hasDerivAt_const (1 : ℝ) (1 : ℂ)).congr_of_eventuallyEq ?_
    filter_upwards [lt_mem_nhds (show (1/2 : ℝ) < 1 by norm_num)] with u hu
    exact ite_eq_right (not_lt.mpr hu.le)

section Kraus
variable {M : Type*} [Fintype M]

def channel (K : J → Matrix M N ℂ) (ρ : Matrix N N ℂ) :=
  ∑ j, K j * ρ * (K j)ᴴ

omit [Fintype M] in
theorem positive (K : J → Matrix M N ℂ) {ρ : Matrix N N ℂ} (p : ρ.PosSemidef) :
    (channel K ρ).PosSemidef :=
  posSemidef_sum Finset.univ (fun i _ => p.mul_mul_conjTranspose_same (K i))

theorem normalized [DecidableEq N] (K : J → Matrix M N ℂ)
    (h : ∑ j, (K j)ᴴ * K j = 1) (ρ : Matrix N N ℂ) :
    (channel K ρ).trace = ρ.trace := by
  unfold channel
  rw [trace_sum]
  calc
    _ = ∑ j, ((K j)ᴴ * K j * ρ).trace := Finset.sum_congr rfl fun j _ => trace_mul_cycle _ _ _
    _ = _ := by rw [← trace_sum, ← Finset.sum_mul, h, Matrix.one_mul]

/-- Any auxiliary reference goes first in this basis. The Kraus dilation
    acts on the second factor and never discards off-diagonal blocks. -/
theorem reference [DecidableEq N] (R : Type*) [Fintype R] [DecidableEq R]
    (K : J → Matrix M N ℂ) (h : ∑ j, (K j)ᴴ * K j = 1)
    {ρ : Matrix (R × N) (R × N) ℂ} (p : ρ.PosSemidef) :
    let ext := fun j => (1 : Matrix R R ℂ) ⊗ₖ K j
    (channel ext ρ).PosSemidef ∧ (channel ext ρ).trace = ρ.trace := by
  dsimp only
  refine ⟨positive _ p, normalized _ ?_ _⟩
  simp only [conjTranspose_kronecker, conjTranspose_one, ← mul_kronecker_mul,Matrix.one_mul]
  have e : ∑ j, ((1 : Matrix R R ℂ) ⊗ₖ ((K j)ᴴ * K j)) =
      (1 : Matrix R R ℂ) ⊗ₖ ∑ j, ((K j)ᴴ * K j) := by
    ext i k
    simp [Matrix.sum_apply, Finset.mul_sum]
  rw [e,h,one_kronecker_one]

end Kraus

def bad (ρ : Matrix Bool Bool ℂ) : Matrix Bool Bool ℂ :=
  diagonal (fun j => if j then 2*ρ.trace else -ρ.trace)

theorem traceOnly :
    (∀ ρ, (bad ρ).trace = ρ.trace) ∧
    ∃ ρ, ρ.PosSemidef ∧ ρ.trace = 1 ∧ ¬ (bad ρ).PosSemidef := by
  constructor
  · intro ρ
    simp [bad]
    ring
  let ρ : Matrix Bool Bool ℂ := diagonal (fun j => if j then 1 else 0)
  have one : ρ.trace = 1 := by simp [ρ]
  refine ⟨ρ,posSemidef_diagonal_iff.mpr ?_,one,?_⟩
  · intro i; cases i <;> simp
  intro p
  have h : 0 ≤ bad ρ false false := p.diag_nonneg
  norm_num [bad,one] at h

end
end NyeStack.Quantum
```
