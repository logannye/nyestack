# IntakeMotion

```lean
import Physlib.ClassicalMechanics.DampedHarmonicOscillator.Basic
import Stability
import Mathlib.LinearAlgebra.Matrix.Notation
import Mathlib.Tactic.FinCases

/-!
# Damped motion in fixed length and time units

The first coordinate is displacement, the second is its derivative in the
same time coordinate. The numerical coefficients a and b are stiffness and
friction divided by mass. The quadratic form has units of velocity squared.
-/

namespace NyeStack.Intake.Motion
open Matrix Filter
open scoped Topology ComplexOrder
noncomputable section

def dynamics (a b : ℝ) : Matrix (Fin 2) (Fin 2) ℝ :=
  !![0, 1; -a, -b]

def metric (a b : ℝ) : Matrix (Fin 2) (Fin 2) ℝ :=
  !![2*a + b^2, b; b, 2]

def loss (A P : Matrix (Fin 2) (Fin 2) ℝ) := -(Aᵀ * P + P * A)

theorem metricPositive {a : ℝ} (ha : 0 < a) (b : ℝ) : (metric a b).PosDef := by
  apply PosDef.of_dotProduct_mulVec_pos
  · apply IsHermitian.ext
    intro i j
    fin_cases i <;> fin_cases j <;> simp [metric]
  intro x hx
  rw [star_trivial]
  have expand : x ⬝ᵥ (metric a b *ᵥ x) =
      2*a*(x 0)^2 + (b*x 0 + x 1)^2 + (x 1)^2 := by
    simp [metric, mulVec, dotProduct, Fin.sum_univ_two]
    ring
  rw [expand]
  by_cases h : x 0 = 0
  · have nz : x 1 ≠ 0 := by
      intro h1
      apply hx
      funext i
      fin_cases i
      · exact h
      · exact h1
    exact add_pos_of_nonneg_of_pos
      (add_nonneg (mul_nonneg (by positivity) (sq_nonneg _)) (sq_nonneg _))
      (sq_pos_of_ne_zero nz)
  exact add_pos_of_pos_of_nonneg (add_pos_of_pos_of_nonneg
    (mul_pos (by positivity) (sq_pos_of_ne_zero h)) (sq_nonneg _)) (sq_nonneg _)

theorem lossFormula (a b : ℝ) :
    loss (dynamics a b) (metric a b) = diagonal ![2*a*b, 2*b] := by
  ext i j
  fin_cases i <;> fin_cases j <;>
    simp [dynamics, metric, loss, Matrix.mul_apply, Fin.sum_univ_two, diagonal] <;> ring

theorem strictLoss {a b : ℝ} (ha : 0 < a) (hb : 0 < b) :
    (loss (dynamics a b) (metric a b)).PosDef := by
  rw [lossFormula]
  apply PosDef.diagonal
  intro i
  fin_cases i
  · exact mul_pos (mul_pos zero_lt_two ha) hb
  · exact mul_pos zero_lt_two hb

/-- No quadratic form can have strict loss on all nonzero undamped states. -/
theorem undamped {a : ℝ} (ha : 0 < a) (P : Matrix (Fin 2) (Fin 2) ℝ) :
    ¬ (loss (dynamics a 0) P).PosDef := by
  intro h
  have h₀ := Stability.energyPositive h ![1, 0] (fun e => one_ne_zero (congrFun e 0))
  have h₁ := Stability.energyPositive h ![0, 1] (fun e => one_ne_zero (congrFun e 1))
  simp [Stability.energy, loss, dynamics, mulVec, dotProduct, Matrix.mul_apply,
    Fin.sum_univ_two] at h₀ h₁
  linarith only [h₀, mul_lt_mul_of_pos_left h₁ ha]

/-- Twice the mechanical energy per unit mass fails the strict test even
with damping. The displacement is one and the velocity vanishes. -/
theorem turningPoint (a b : ℝ) :
    ¬ (loss (dynamics a b) (diagonal ![a, 1])).PosDef := by
  intro h
  have bad := Stability.energyPositive h ![1, 0] (fun e => one_ne_zero (congrFun e 0))
  simp [Stability.energy, loss, dynamics, mulVec, dotProduct, Matrix.mul_apply,
    Fin.sum_univ_two, diagonal] at bad

open ContDiff
variable {ι : Type*}

/-- Autonomous linear evolution is smooth on the entire real line. -/
theorem smoothFlow [Fintype ι] (A : Matrix ι ι ℝ) (x : ι → ℝ) :
    ContDiff ℝ ∞ (Stability.flow A x) := by
  have d : Differentiable ℝ (Stability.flow A x) :=
    fun t => (Stability.flowDerivative A x t).differentiableAt
  have eq : deriv (Stability.flow A x) = Stability.generator A ∘ Stability.flow A x :=
    funext fun t => (Stability.flowDerivative A x t).deriv
  apply contDiff_infty.mpr
  intro n
  induction n with
  | zero => simpa using d.continuous
  | succ n ih =>
    rw [Nat.cast_succ, contDiff_succ_iff_deriv, eq]
    exact ⟨d, by simp, (Stability.generator A).contDiff.comp ih⟩

def readout (i : ι) : (ι → ℝ) →L[ℝ] EuclideanSpace ℝ (Fin 1) :=
  (EuclideanSpace.equiv (Fin 1) ℝ).symm.toContinuousLinearMap.comp
    (ContinuousLinearMap.pi (fun _ => ContinuousLinearMap.proj i))

theorem readout_apply (i : ι) (x : ι → ℝ) (j : Fin 1) :
    readout i x j = x i := rfl

theorem readDerivative [Fintype ι] (i : ι) (A : Matrix ι ι ℝ)
    (x : ι → ℝ) (t : ℝ) :
    HasDerivAt (fun s => readout i (Stability.flow A x s))
      (readout i (A *ᵥ Stability.flow A x t)) t :=
  (readout i).hasFDerivAt.comp_hasDerivAt t (Stability.flowDerivative A x t)

open ClassicalMechanics Time

/-- Position and velocity in the physical time coordinate. -/
def phase (z : Time → EuclideanSpace ℝ (Fin 1)) (t : ℝ) : Fin 2 → ℝ :=
  ![z (Time.toRealCLE.symm t) 0, ∂ₜ z (Time.toRealCLE.symm t) 0]

def system (S : DampedHarmonicOscillator) :=
  dynamics (S.m⁻¹ * S.k) (S.m⁻¹ * S.γ)

theorem phaseDerivative (S : DampedHarmonicOscillator)
    (z : Time → EuclideanSpace ℝ (Fin 1)) (hz : ContDiff ℝ 2 z)
    (h : S.EquationOfMotion z) (t : ℝ) :
    HasDerivAt (phase z) (system S *ᵥ phase z t) t := by
  let p : EuclideanSpace ℝ (Fin 1) →L[ℝ] ℝ := EuclideanSpace.proj 0
  have dq := p.hasFDerivAt.comp_hasDerivAt t
    (Time.hasDerivAt_comp_toRealCLE_symm z t (hz.differentiable (by norm_num) _))
  have dv := p.hasFDerivAt.comp_hasDerivAt t
    (Time.hasDerivAt_comp_toRealCLE_symm (∂ₜ z) t
      (Time.deriv_differentiable_of_contDiff_two z hz _))
  rw [S.acceleration_eq_of_equationOfMotion z h] at dv
  apply hasDerivAt_pi.mpr
  intro i
  fin_cases i
  · simpa [phase, system, dynamics, mulVec, dotProduct, Fin.sum_univ_two,
      Function.comp_def, p] using dq
  · simpa [phase, system, dynamics, mulVec, dotProduct, Fin.sum_univ_two,
      Function.comp_def, p] using dv

/-- The entire phase curve, including its initial state, follows the
matrix exponential. This identification also holds without friction. -/
theorem phaseFlow (S : DampedHarmonicOscillator)
    (z : Time → EuclideanSpace ℝ (Fin 1)) (hz : ContDiff ℝ 2 z)
    (h : S.EquationOfMotion z) :
    phase z = Stability.flow (system S) (phase z 0) :=
  (Stability.flowUnique _ _).unique ⟨rfl, phaseDerivative S z hz h⟩
    ⟨Stability.flowStart _ _, Stability.flowDerivative _ _⟩

/-- One choice of initial tolerance works for all supplied solutions. -/
theorem asymptotic (S : DampedHarmonicOscillator) (hb : 0 < S.γ) :
    (∀ ε : ℝ, 0 < ε → ∃ radius : ℝ, 0 < radius ∧
      ∀ z : Time → EuclideanSpace ℝ (Fin 1), ContDiff ℝ 2 z → S.EquationOfMotion z →
        ‖phase z 0‖ < radius → ∀ t : ℝ, 0 ≤ t → ‖phase z t‖ < ε) ∧
    (∀ z : Time → EuclideanSpace ℝ (Fin 1), ContDiff ℝ 2 z → S.EquationOfMotion z →
      Tendsto (phase z) atTop (𝓝 0)) := by
  have ha := mul_pos (inv_pos.mpr S.m_pos) S.k_pos
  have hf := mul_pos (inv_pos.mpr S.m_pos) hb
  obtain ⟨stable, attract⟩ := Stability.continuousMatrix
    (metricPositive ha _) (strictLoss ha hf)
  constructor
  · intro ε he
    obtain ⟨radius, hd, bound⟩ := stable ε he
    refine ⟨radius, hd, ?_⟩
    intro z hz h small t ht
    rw [phaseFlow S z hz h]
    exact bound _ small t ht
  · intro z hz h
    rw [phaseFlow S z hz h]
    exact attract _

/-- The supplied energy law gives zero derivative at rest, even when
the displacement is nonzero. -/
theorem atRest (S : DampedHarmonicOscillator)
    (z : Time → EuclideanSpace ℝ (Fin 1)) (hz : ContDiff ℝ ∞ z)
    (h : S.EquationOfMotion z) (t : Time) (rest : ∂ₜ z t = 0) :
    ∂ₜ (S.energy z) t = 0 := by
  rw [S.energy_dissipation_rate z t h hz, rest, inner_zero_left, mul_zero]

/-- Read either coordinate of the flow as a physical curve. -/
def component (S : DampedHarmonicOscillator) (x : Fin 2 → ℝ) (i : Fin 2) (t : Time) :=
  readout i (Stability.flow (system S) x (Time.toRealCLE t))

theorem componentDeriv (S : DampedHarmonicOscillator) (x : Fin 2 → ℝ)
    (i : Fin 2) (t : Time) :
    ∂ₜ (component S x i) t =
      readout i (system S *ᵥ Stability.flow (system S) x (Time.toRealCLE t)) :=
  Time.deriv_comp_toRealCLE_of_hasDerivAt (fun s => readout i (Stability.flow (system S) x s))
    t _ (readDerivative i _ x _)

theorem velocity (S : DampedHarmonicOscillator) (x : Fin 2 → ℝ) :
    ∂ₜ (component S x 0) = component S x 1 := by
  funext t
  rw [componentDeriv]
  ext j
  simp [readout_apply, component, system, dynamics, dotProduct, Fin.sum_univ_two]

/-- Every initial state is attained by a global smooth solution of
the original second-order equation. This includes zero damping. -/
theorem realize (S : DampedHarmonicOscillator) (x : Fin 2 → ℝ) :
    ∃ z : Time → EuclideanSpace ℝ (Fin 1),
      ContDiff ℝ ∞ z ∧ S.EquationOfMotion z ∧ phase z 0 = x := by
  refine ⟨component S x 0, (readout (0 : Fin 2)).contDiff.comp
    ((smoothFlow (system S) x).comp Time.toRealCLE.contDiff), ?_, ?_⟩
  · intro t
    rw [velocity, componentDeriv]
    ext j
    simp [readout_apply, component, system, dynamics, dotProduct, Fin.sum_univ_two]
    have hm := S.m_ne_zero
    field_simp
    ring
  · unfold phase
    rw [velocity]
    funext i
    fin_cases i <;> simp [component, readout_apply, Stability.flowStart]

/-- At a nonzero turning state the mechanical energy derivative is
zero even for a strictly damped oscillator. -/
theorem zeroEnergyRate (S : DampedHarmonicOscillator) :
    ∃ z : Time → EuclideanSpace ℝ (Fin 1),
      ContDiff ℝ ∞ z ∧ S.EquationOfMotion z ∧ phase z 0 = ![1, 0] ∧
      ∂ₜ (S.energy z) (Time.toRealCLE.symm 0) = 0 := by
  obtain ⟨z, hz, h, hx⟩ := realize S ![1, 0]
  refine ⟨z, hz, h, hx, atRest S z hz h _ ?_⟩
  ext j
  fin_cases j
  exact congrFun hx 1

/-- Observing the position alone loses the velocity. Even at the
initial time, no deterministic function of position works for all
smooth trajectories of this fixed oscillator. -/
theorem positionAlone (S : DampedHarmonicOscillator) :
    ¬ ∃ f : ℝ → ℝ, ∀ z : Time → EuclideanSpace ℝ (Fin 1),
      ContDiff ℝ ∞ z → S.EquationOfMotion z →
      phase z 0 1 = f (phase z 0 0) := by
  rintro ⟨f, law⟩
  have atZero (v : ℝ) : v = f 0 := by
    obtain ⟨z, hz, h, hx⟩ := realize S ![0, v]
    have hv := law z hz h
    rw [hx] at hv
    exact hv
  have conflict := (atZero 1).trans (atZero (-1)).symm
  norm_num at conflict

end
end NyeStack.Intake.Motion
```
