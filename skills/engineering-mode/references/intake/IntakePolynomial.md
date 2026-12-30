# IntakePolynomial

```lean
import SOS.Mathlib.Verifier
import Stability
import Mathlib.LinearAlgebra.Matrix.Notation
import Mathlib.Tactic.FinCases

/-!
# Rational polynomial certificates for stability and constrained minima

All variables are real. The certificate checker operates on rational
polynomials. Each application identifies the checked polynomial with the
original real slack and proves the constraint translation at every input.
-/

namespace NyeStack.Intake.Squares
open SOS Matrix Filter
open scoped Topology ComplexOrder
noncomputable section

variable {n : ℕ}

/-- A certificate for a lower bound over an arbitrary domain. The argument
map need only carry admissible inputs to admissible valuations. -/
theorem boundOn {α : Type*} (D : Set α) (f : α → ℝ) (lower : ℝ)
    (arg : α → Fin n → ℝ) (p : SOS.Poly n) (gs ps : List (SOS.Poly n))
    (cert : Certificate n)
    (check : cert.checks (.closed p.toCMv) (gs.map Poly.toCMv) (ps.map Poly.toCMv) = true)
    (slack : ∀ x ∈ D, p.evalReal (arg x) = f x - lower)
    (ineq : ∀ x ∈ D, ∀ g ∈ gs, 0 ≤ g.evalReal (arg x))
    (eq : ∀ x ∈ D, ∀ q ∈ ps, q.evalReal (arg x) = 0) :
    ∀ x ∈ D, lower ≤ f x := by
  intro x hx
  apply sub_nonneg.mp
  apply nonneg_orig_of_aeval (slack x hx)
  apply sos_sound _ _ _ _ check
  · intro g hg
    obtain ⟨r, hr, rfl⟩ := List.mem_map.mp hg
    rw [← Poly.evalReal_eq_aeval]
    exact ineq x hx r hr
  · intro q hq
    obtain ⟨r, hr, rfl⟩ := List.mem_map.mp hq
    rw [← Poly.evalReal_eq_aeval]
    exact eq x hx r hr

/-- A strictly positive margin multiplies the squared coordinate norm.
A proof of plain nonnegativity at all inputs would allow a zero form. -/
structure Margin (P : Matrix (Fin n) (Fin n) ℝ) where
  amount : ℚ
  positive : 0 < amount
  p : SOS.Poly n
  cert : Certificate n
  check : cert.checks (.closed p.toCMv) [] [] = true
  represents : ∀ x, p.evalReal x = Stability.energy P x - (amount : ℝ) * (x ⬝ᵥ x)

theorem Margin.bound {P : Matrix (Fin n) (Fin n) ℝ} (m : Margin P) (x : Fin n → ℝ) :
    (m.amount : ℝ) * (x ⬝ᵥ x) ≤ Stability.energy P x := by
  apply sub_nonneg.mp
  exact nonneg_orig_of_aeval (m.represents x)
    (sos_sound _ [] [] m.cert m.check x (by simp) (by simp))

theorem Margin.posDef {P : Matrix (Fin n) (Fin n) ℝ} (m : Margin P)
    (symm : P.IsHermitian) : P.PosDef := by
  apply PosDef.of_dotProduct_mulVec_pos symm
  intro x hx
  have hs : 0 < star x ⬝ᵥ x := dotProduct_star_self_pos_iff.mpr hx
  rw [star_trivial] at hs ⊢
  exact (mul_pos (Rat.cast_pos.mpr m.positive) hs).trans_le (m.bound x)

/-- Transfer both certificates to the discrete Lyapunov theorem. The
dynamics are synchronous and the stability statement uses the sup norm. -/
theorem stable {P A : Matrix (Fin n) (Fin n) ℝ} (symm : P.IsHermitian)
    (value : Margin P) (decrease : Margin (P - Aᵀ * P * A)) :
    (∀ ε : ℝ, 0 < ε → ∃ r : ℝ, 0 < r ∧ ∀ x, ‖x‖ < r → ∀ k : ℕ,
      ‖(fun v => A *ᵥ v)^[k] x‖ < ε) ∧
    (∀ x, Tendsto (fun k : ℕ => (fun v => A *ᵥ v)^[k] x) atTop (𝓝 0)) := by
  apply Stability.discreteMatrix (value.posDef symm)
  apply decrease.posDef
  exact symm.sub (by simpa using isHermitian_conjTranspose_mul_mul A symm)

/-- This shear can expand the coordinate sup norm at the first step. -/
def shear : Matrix (Fin 2) (Fin 2) ℝ := !![1/2, 1; 0, 1/2]

def weight : Matrix (Fin 2) (Fin 2) ℝ := !![2, 0; 0, 8]

def valueSlack : SOS.Poly 2 :=
  .add (.mul (.const (3/2)) (.pow (.var 0) 2)) (.mul (.const (15/2)) (.pow (.var 1) 2))

def lossSlack : SOS.Poly 2 :=
  .sub (.add (.pow (.var 0) 2) (.mul (.const (7/2)) (.pow (.var 1) 2)))
    (.mul (.const 2) (.mul (.var 0) (.var 1)))

def valueWitness : Certificate 2 :=
  Certificate.fromDecompiled [([], [(3/2, .var 0), (15/2, .var 1)])]

def lossWitness : Certificate 2 :=
  Certificate.fromDecompiled [([], [(1, .sub (.var 0) (.var 1)), (5/2, .var 1)])]

theorem valueCheck : valueWitness.checks (.closed valueSlack.toCMv) [] [] = true := by
  decide +kernel

theorem lossCheck : lossWitness.checks (.closed lossSlack.toCMv) [] [] = true := by
  decide +kernel

def valueMargin : Margin weight where
  amount := 1/2
  positive := by norm_num
  p := valueSlack
  cert := valueWitness
  check := valueCheck
  represents := by
    intro x
    norm_num [valueSlack, Poly.evalReal, Stability.energy, weight, mulVec, dotProduct,
      Fin.sum_univ_two]
    ring

def lossMargin : Margin (weight - shearᵀ * weight * shear) where
  amount := 1/2
  positive := by norm_num
  p := lossSlack
  cert := lossWitness
  check := lossCheck
  represents := by
    intro x
    rw [Stability.oneStep]
    norm_num [lossSlack, Poly.evalReal, Stability.energy, shear, weight, mulVec, dotProduct,
      Fin.sum_univ_two]
    ring

theorem weightSymmetric : weight.IsHermitian := by
  apply IsHermitian.ext
  intro i j
  fin_cases i <;> fin_cases j <;> simp [weight]

theorem shearStable :
    (∀ ε : ℝ, 0 < ε → ∃ r : ℝ, 0 < r ∧ ∀ x, ‖x‖ < r → ∀ k : ℕ,
      ‖(fun v => shear *ᵥ v)^[k] x‖ < ε) ∧
    (∀ x, Tendsto (fun k : ℕ => (fun v => shear *ᵥ v)^[k] x) atTop (𝓝 0)) :=
  stable weightSymmetric valueMargin lossMargin

/-- The identity update preserves every energy and can never have
a positive loss margin in positive dimension. -/
theorem identityFailure [NeZero n] (P : Matrix (Fin n) (Fin n) ℝ) :
    (∀ x, Stability.energy P ((1 : Matrix (Fin n) (Fin n) ℝ) *ᵥ x) =
      Stability.energy P x) ∧
    ¬ Nonempty (Margin (P - (1 : Matrix (Fin n) (Fin n) ℝ)ᵀ * P * 1)) := by
  refine ⟨by simp, ?_⟩
  simp only [transpose_one, one_mul, mul_one, sub_self]
  rintro ⟨m⟩
  have h := Stability.energyPositive (m.posDef (by simp)) 1 one_ne_zero
  simp [Stability.energy] at h

theorem shearLoss (x : Fin 2 → ℝ) :
    (1/2 : ℝ) * (x ⬝ᵥ x) ≤ Stability.energy weight x - Stability.energy weight (shear *ᵥ x) := by
  have h := lossMargin.bound x
  rw [Stability.oneStep] at h
  norm_num [lossMargin] at h ⊢
  exact h

/-- Strict Lyapunov decrease need not give one-step norm contraction. -/
theorem initialGrowth :
    ‖(1 : Fin 2 → ℝ)‖ < ‖shear *ᵥ (1 : Fin 2 → ℝ)‖ := by
  refine lt_of_lt_of_le ?_ (norm_le_pi_norm _ 0)
  norm_num [shear, mulVec, dotProduct, Fin.sum_univ_two, Real.norm_eq_abs]

/-! Minimize squared distance to (9, 0, 0) with y ≥ x² and z = x + y.
The certificate also bounds squared distance to the unique minimizer. -/

def feasible : Set (Fin 3 → ℝ) :=
  {v | v 0 ^ 2 ≤ v 1 ∧ v 2 = v 0 + v 1}

def cost (v : Fin 3 → ℝ) : ℝ :=
  (v 0 - 9)^2 + v 1^2 + v 2^2

def minimizer : Fin 3 → ℝ := ![1, 1, 2]

def costPoly : SOS.Poly 3 :=
  .add (.add (.pow (.sub (.var 0) (.const 9)) 2) (.pow (.var 1) 2)) (.pow (.var 2) 2)

def distancePoly : SOS.Poly 3 :=
  .add (.add (.pow (.sub (.var 0) (.const 1)) 2) (.pow (.sub (.var 1) (.const 1)) 2))
    (.pow (.sub (.var 2) (.const 2)) 2)

def costSlack : SOS.Poly 3 := .sub (.sub costPoly distancePoly) (.const 69)

def epigraph : SOS.Poly 3 := .sub (.var 1) (.pow (.var 0) 2)

def balance : SOS.Poly 3 := .sub (.var 2) (.add (.var 0) (.var 1))

/-- After removing the squared distance, the remaining slack is
6(x − 1)² + 6(y − x²) + 4(z − x − y). -/
def costWitness : Certificate 3 := Certificate.fromDecompiled
  [([], [(6, .sub (.var 0) (.const 1))]), ([0], [(6, .const 1)])] [.const 4]

theorem costCheck :
    costWitness.checks (.closed costSlack.toCMv) [epigraph.toCMv] [balance.toCMv] = true := by
  decide +kernel

theorem growth : ∀ v ∈ feasible, 69 ≤ cost v - (v - minimizer) ⬝ᵥ (v - minimizer) := by
  refine boundOn feasible _ 69 id costSlack [epigraph] [balance] costWitness costCheck ?_ ?_ ?_
  · intro v _
    norm_num [costSlack, costPoly, distancePoly, Poly.evalReal, cost, minimizer,
      dotProduct, Fin.sum_univ_succ]
    ring
  · intro v hv g hg
    obtain rfl := List.mem_singleton.mp hg
    exact sub_nonneg.mpr hv.1
  · intro v hv q hq
    obtain rfl := List.mem_singleton.mp hq
    exact sub_eq_zero.mpr hv.2

/-- On any feasible domain the same squared-distance estimate gives
attainment, a global lower bound and uniqueness. -/
theorem ofGrowth (D : Set (Fin n → ℝ)) (f : (Fin n → ℝ) → ℝ) (a : ℝ) (w : Fin n → ℝ)
    (hw : w ∈ D) (ha : f w = a)
    (gap : ∀ v ∈ D, a ≤ f v - (v - w) ⬝ᵥ (v - w)) :
    IsLeast (f '' D) a ∧ ∀ v ∈ D, f v = a ↔ v = w := by
  have strict (v) (hv : v ∈ D) (hne : v ≠ w) : a < f v := by
    have hpos := dotProduct_star_self_pos_iff.mpr (sub_ne_zero.mpr hne)
    rw [star_trivial] at hpos
    exact (gap v hv).trans_lt (sub_lt_self _ hpos)
  constructor
  · refine ⟨⟨w, hw, ha⟩, ?_⟩
    rintro _ ⟨v, hv, rfl⟩
    by_cases h : v = w
    · exact (h ▸ ha : f v = a).ge
    exact (strict v hv h).le
  · intro v hv
    constructor
    · intro h
      by_contra ne
      exact (strict v hv ne).ne h.symm
    · rintro rfl
      exact ha

theorem minimum :
    IsLeast (cost '' feasible) 69 ∧ ∀ v ∈ feasible, cost v = 69 ↔ v = minimizer :=
  ofGrowth feasible cost 69 minimizer (by norm_num [feasible, minimizer])
    (by norm_num [cost, minimizer]) growth

theorem droppedConstraints :
    (∃ v : Fin 3 → ℝ, v 0 ^ 2 ≤ v 1 ∧ cost v < 69) ∧
    (∃ v : Fin 3 → ℝ, v 2 = v 0 + v 1 ∧ cost v < 69) := by
  constructor
  · exact ⟨![1, 1, 0], by norm_num, by norm_num [cost]⟩
  · exact ⟨![3, 0, 3], by norm_num, by norm_num [cost]⟩

/-- Reversing the inequality invalidates this certificate. A failed check
alone makes no assertion about other possible witnesses. -/
theorem reversedConstraint : costWitness.checks (.closed costSlack.toCMv)
    [(.neg epigraph : SOS.Poly 3).toCMv] [balance.toCMv] = false := by
  decide +kernel

end
end NyeStack.Intake.Squares
```
