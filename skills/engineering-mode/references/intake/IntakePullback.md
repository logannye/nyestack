# IntakePullback

```lean
import Mathlib.Analysis.Calculus.Gradient.Basic
import Mathlib.Analysis.InnerProductSpace.Calculus
import Mathlib.Analysis.Calculus.Deriv.Add
import Mathlib.Analysis.Calculus.Deriv.Mul
import Mathlib.Analysis.Calculus.Deriv.Pow
import Mathlib.Analysis.Calculus.FDeriv.Mul
import Mathlib.Analysis.InnerProductSpace.Adjoint
import Mathlib.Tactic.Ring

/-! Reverse differentiation in real Hilbert spaces. The differentiated input is the
parameter of the whole network. Training data may be fixed in the layer closures. -/

namespace NyeStack.Intake

open ContinuousLinearMap
open scoped InnerProduct

variable {P H Y : Type*}
  [NormedAddCommGroup P] [InnerProductSpace ℝ P] [CompleteSpace P]
  [NormedAddCommGroup H] [InnerProductSpace ℝ H] [CompleteSpace H]
  [NormedAddCommGroup Y] [InnerProductSpace ℝ Y] [CompleteSpace Y]

/-- A local reverse pass must deliver the primal and the action on every cotangent. -/
structure PullbackAt (f : P → H) (p : P) (pass : H × (H → P)) : Prop where
  primal : pass.1 = f p
  smooth : DifferentiableAt ℝ f p
  reverse : ∀ v, pass.2 v = ((fderiv ℝ f p)†) v

/-- The second pass sees the first output. Backwards, the order is reversed. -/
def reversePair (first : H × (H → P)) (second : H → Y × (Y → H)) : Y × (Y → P) :=
  let next := second first.1
  (next.1, fun v => first.2 (next.2 v))

/-- Compose at the actual hidden state. The output is another pass so this rule
iterates at arbitrary depth, including when successive layer dimensions differ. -/
theorem PullbackAt.thenLayer {f : P → H} {g : H → Y} {p : P}
    {first : H × (H → P)} {second : H → Y × (Y → H)}
    (hf : PullbackAt f p first) (hg : PullbackAt g (f p) (second (f p))) :
    PullbackAt (g ∘ f) p (reversePair first second) := by
  refine ⟨?_, hg.smooth.comp p hf.smooth, ?_⟩
  · change (second first.1).1 = g (f p)
    rw [hf.primal, hg.primal]
  · intro v
    change first.2 ((second first.1).2 v) = _
    rw [hf.primal, hf.reverse, hg.reverse, fderiv_comp p hg.smooth hf.smooth, adjoint_comp]
    rfl

/-- The backwards seed for a real loss is one. Differentiability is part of the
conclusion, so a fallback derivative at a nonsmooth point cannot certify a pass. -/
theorem PullbackAt.scalar {f : P → ℝ} {p : P} {pass : ℝ × (ℝ → P)}
    (hf : PullbackAt f p pass) : HasGradientAt f (pass.2 1) p := by
  have h : pass.2 1 = gradient f p := by
    apply ext_inner_right ℝ
    intro v
    rw [hf.reverse, adjoint_inner_left, inner_gradient_left, Real.inner_apply, one_mul]
  rw [h]
  exact hf.smooth.hasGradientAt

/-- A real derivative supplies a concrete reverse rule, independent of the abstract
Fréchet representation of the derivative. -/
theorem oneWeight {f : ℝ → ℝ} {x d : ℝ} (hd : HasDerivAt f d x) :
    PullbackAt f x (f x, fun v => d * v) := by
  refine ⟨rfl, hd.differentiableAt, ?_⟩
  intro v
  apply ext_inner_right ℝ
  intro u
  rw [adjoint_inner_left, hd.hasFDerivAt.fderiv]
  simp [smul_eq_mul]
  ring

/-- The fixed input x is scaled by the trainable weight w, then squared.
The second reverse rule uses the saved activation w * x. -/
theorem savedActivation (w x : ℝ) :
    HasGradientAt (fun p : ℝ => (p * x) ^ 2) (x * (2 * (w * x))) w := by
  have hf : HasDerivAt (fun p : ℝ => p * x) x w := by
    simpa using (hasDerivAt_id' w).mul_const x
  have hg (z : ℝ) : HasDerivAt (fun t : ℝ => t ^ 2) (2 * z) z := by
    simpa using (hasDerivAt_id' z).fun_pow 2
  let next := fun z : ℝ => (z ^ 2, fun v : ℝ => 2 * z * v)
  have h := ((oneWeight hf).thenLayer (second := next) (oneWeight (hg (w * x)))).scalar
  change HasGradientAt (fun p : ℝ => (p * x) ^ 2) (x * (2 * (w * x) * 1)) w at h
  rwa [mul_one] at h

/-- Independent parameter gradient formula for a layer followed by a loss. -/
theorem layerGradient {f : P → H} {loss : H → ℝ} {p : P}
    (hf : DifferentiableAt ℝ f p) (hl : DifferentiableAt ℝ loss (f p)) :
    HasGradientAt (loss ∘ f) (((fderiv ℝ f p)†) (gradient loss (f p))) p := by
  have h : gradient (loss ∘ f) p = ((fderiv ℝ f p)†) (gradient loss (f p)) := by
    apply ext_inner_right ℝ
    intro v
    rw [adjoint_inner_left, inner_gradient_left, inner_gradient_left, fderiv_comp p hl hf]
    rfl
  rw [← h]
  exact (hl.comp p hf).hasGradientAt

/-- A smooth two-layer network with input fixed and two trainable weights selected
by continuous linear coordinates. The second layer depends both on its own parameter
and on the square activation of the first layer. The loss can be any differentiable
scalar function at the prediction. -/
theorem squareLayerGradient (a b : P →L[ℝ] ℝ) (x : ℝ) (p : P) {loss : ℝ → ℝ}
    (hl : DifferentiableAt ℝ loss (b p * (a p * x) ^ 2)) :
    HasGradientAt (fun θ => loss (b θ * (a θ * x) ^ 2))
      ((((b p * (2 * (a p * x) * x)) • a + (a p * x) ^ 2 • b)†)
        (gradient loss (b p * (a p * x) ^ 2))) p := by
  let f := fun θ => b θ * (a θ * x) ^ 2
  have hf : HasFDerivAt f ((b p * (2 * (a p * x) * x)) • a + (a p * x) ^ 2 • b) p := by
    have ha := (a.hasFDerivAt (x := p)).mul_const x
    have h := b.hasFDerivAt.mul (ha.mul ha)
    rw [show f = (⇑b * ((fun θ => a θ * x) * (fun θ => a θ * x))) by
          funext θ; simp [f, sq]]
    refine h.congr_fderiv ?_
    ext v
    simp [smul_eq_mul]
    ring
  have h := layerGradient (loss := loss) hf.differentiableAt hl
  rw [hf.fderiv] at h
  exact h

/-- Least squares uses the same backwards rule with residual seed twice the error. -/
theorem leastSquaresGradient (A : P →L[ℝ] H) (b : H) (p : P) :
    HasGradientAt (fun θ => ‖A θ - b‖ ^ 2) ((A†) (2 • (A p - b))) p := by
  have hf := (A.hasFDerivAt (x := p)).sub_const b
  have hl := (hasStrictFDerivAt_norm_sq (A p - b)).hasFDerivAt
  have h := layerGradient (loss := fun y => ‖y‖ ^ 2) hf.differentiableAt hl.differentiableAt
  have hseed : gradient (fun y : H => ‖y‖ ^ 2) (A p - b) = 2 • (A p - b) := by
    apply ext_inner_right ℝ
    intro v
    rw [inner_gradient_left, hl.fderiv]
    simp [two_smul, inner_add_left, inner_sub_left]
  rw [hf.fderiv] at h
  rw [hseed] at h
  exact h

/-- A value assigned by convention at the ReLU kink cannot be an ordinary derivative. -/
theorem reluKink : ¬ DifferentiableAt ℝ (fun x : ℝ => max x 0) 0 := by
  intro h
  let f := fun x : ℝ => max x 0
  have hneg : deriv f 0 = 0 := by
    apply (uniqueDiffOn_Iic _ _ Set.self_mem_Iic).eq_deriv _ h.hasDerivAt.hasDerivWithinAt
    exact (hasDerivWithinAt_const (0 : ℝ) _ (0 : ℝ)).congr_of_mem
      (fun _ hx => max_eq_right hx) Set.self_mem_Iic
  have hpos : deriv f 0 = 1 := by
    apply (uniqueDiffOn_Ici _ _ Set.self_mem_Ici).eq_deriv _ h.hasDerivAt.hasDerivWithinAt
    exact (hasDerivWithinAt_id _ _).congr_of_mem (fun _ hx => max_eq_left hx) Set.self_mem_Ici
  exact zero_ne_one (hneg.symm.trans hpos)

/-- Evaluating the square layer before the shift changes the parameter gradient. -/
theorem orderMatters :
    gradient (fun w : ℝ => (w + 1) ^ 2) 1 ≠ gradient (fun w : ℝ => w ^ 2 + 1) 1 := by
  have h₁ := ((hasDerivAt_id' (1 : ℝ)).add_const 1).fun_pow 2
  have h₂ := ((hasDerivAt_id' (1 : ℝ)).fun_pow 2).add_const 1
  rw [h₁.hasGradientAt'.gradient, h₂.hasGradientAt'.gradient]
  norm_num

/-- The first derivative varies the weight with input fixed at three. Exchanging
the roles and varying the input at weight two gives a different scalar. -/
theorem inputIsNotParameter :
    gradient (fun w : ℝ => w * 3) 2 ≠ gradient (fun x : ℝ => 2 * x) 3 := by
  have h₁ := (hasDerivAt_id' (2 : ℝ)).mul_const (3 : ℝ)
  have h₂ := (hasDerivAt_id' (3 : ℝ)).const_mul (2 : ℝ)
  rw [h₁.hasGradientAt'.gradient, h₂.hasGradientAt'.gradient]
  norm_num

end NyeStack.Intake
```
