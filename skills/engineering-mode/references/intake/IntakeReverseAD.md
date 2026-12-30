# IntakeReverseAD

```lean
import IntakePullback
import NumLeanAD.AD.HasRevFDeriv.Lambda

/-! Compare NumLeanAD's value and adjoint relation with Mathlib's Fréchet derivative
on the same real inner product spaces. No conversion of a raw tensor layout is assumed. -/

namespace NyeStack.Intake

open ContinuousLinearMap
open scoped InnerProduct

variable {P H Y : Type*}
  [NormedAddCommGroup P] [InnerProductSpace ℝ P] [CompleteSpace P]
  [NormedAddCommGroup H] [InnerProductSpace ℝ H] [CompleteSpace H]
  [NormedAddCommGroup Y] [InnerProductSpace ℝ Y] [CompleteSpace Y]

/-- Restrict NumLeanAD's global rule to the point of use. Its adjoint and the
Mathlib adjoint agree on each seed by nondegeneracy of this inner product. -/
theorem realReverseAt {f : P → H} {rev : P → H × (H → P)}
    (h : NumLeanAD.HasRevFDeriv ℝ f rev) (p : P) : PullbackAt f p (rev p) := by
  obtain ⟨D, hd, ha⟩ := h.deriv
  refine ⟨h.val p, (hd p).differentiableAt, ?_⟩
  intro v
  apply ext_inner_right ℝ
  intro u
  rw [(hd p).fderiv, adjoint_inner_left]
  exact (ha p).adjoint_inner_left u v

/-- NumLeanAD composes the actual reverse passes. Independently, the Mathlib
comparison for each layer determines the composition's parameter pullback. -/
theorem reverseAgreement {f : P → H} {g : H → Y} {first : P → H × (H → P)}
    {second : H → Y × (Y → H)} (hf : NumLeanAD.HasRevFDeriv ℝ f first)
    (hg : NumLeanAD.HasRevFDeriv ℝ g second) (p : P) :
    PullbackAt (g ∘ f) p (reversePair (first p) second) ∧
      ∀ v, (reversePair (first p) second).2 v =
        ((fderiv ℝ f p)†) (((fderiv ℝ g (f p))†) v) := by
  have h := realReverseAt (NumLeanAD.HasRevFDeriv.comp_rule f g hf hg) p
  refine ⟨h, ?_⟩
  intro v
  have h₁ := realReverseAt hf p
  have h₂ := realReverseAt hg (f p)
  rw [(h₁.thenLayer h₂).reverse, fderiv_comp p h₂.smooth h₁.smooth, adjoint_comp]
  rfl

/-- A real scalar objective receives the ordinary gradient under the one seed. -/
theorem reverseParameter {f : P → H} {loss : H → ℝ} {first : P → H × (H → P)}
    {second : H → ℝ × (ℝ → H)} (hf : NumLeanAD.HasRevFDeriv ℝ f first)
    (hl : NumLeanAD.HasRevFDeriv ℝ loss second) (p : P) :
    HasGradientAt (loss ∘ f) ((reversePair (first p) second).2 1) p :=
  (reverseAgreement hf hl p).1.scalar

/-- A scalar square has reverse program (value, seed ↦ 2 x seed). -/
theorem squareReverse :
    NumLeanAD.HasRevFDeriv ℝ (fun x : ℝ => x * x)
      (fun x => (x * x, fun δ => (2 * x) * δ)) := by
  have hd : ∀ x : ℝ, HasFDerivAt (fun z : ℝ => z * z)
      ((2 * x) • (ContinuousLinearMap.id ℝ ℝ)) x := by
    intro x
    refine ((hasFDerivAt_id (𝕜 := ℝ) x).mul (hasFDerivAt_id x)).congr_fderiv ?_
    apply ContinuousLinearMap.ext
    intro u
    simp [smul_eq_mul]
    ring
  refine ⟨fun _ => rfl, _, hd, ?_⟩
  intro x
  constructor
  intro u v
  rw [Real.inner_apply, Real.inner_apply]
  simp [smul_eq_mul]
  ring

/-- Two genuine nonlinear layers realize the rule on arbitrary real parameters. -/
theorem quarticReverse (w : ℝ) :
    HasGradientAt (fun x : ℝ => (x * x) * (x * x))
      ((2 * w) * ((2 * (w * w)) * 1)) w :=
  reverseParameter squareReverse squareReverse w

end NyeStack.Intake
```
