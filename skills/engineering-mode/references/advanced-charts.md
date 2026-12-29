# Changes of coordinates

Local charts on a topological space with real normed model. Transition derivatives are conditional on differentiability on each side. Signed determinants use finite dimension. These are pointwise conditions on overlaps.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import Tangent
import Mathlib.Topology.OpenPartialHomeomorph.Composition
import Mathlib.Topology.OpenPartialHomeomorph.Continuity
import Mathlib.Analysis.Calculus.FDeriv.Mul
import Mathlib.Analysis.Calculus.FDeriv.Congr
import Mathlib.Analysis.Calculus.FDeriv.Comp
import Mathlib.LinearAlgebra.Determinant
import Mathlib.Tactic.NormNum

namespace NyeStack.Charts

open Filter
open scoped Topology

variable {M : Type*} [TopologicalSpace M] {p : M}

section Topological

variable {E : Type*} [TopologicalSpace E]

/-- Change coordinates from chart a to chart b on their overlap. -/
def change (a b : OpenPartialHomeomorph M E) : OpenPartialHomeomorph E E :=
  a.symm.trans b

variable {a b c : OpenPartialHomeomorph M E}

theorem changePoint (ha : p ∈ a.source) (b : OpenPartialHomeomorph M E) :
    change a b (a p) = b p := by
  change b (a.symm (a p)) = b p
  rw [a.left_inv ha]

theorem overlap (ha : p ∈ a.source) (hb : p ∈ b.source) :
    a p ∈ (change a b).source := by
  refine ⟨a.map_source ha, ?_⟩
  change a.symm (a p) ∈ b.source
  rw [a.left_inv ha]
  exact hb

/-- The two transitions agree as germs, which is needed to differentiate the identity. -/
theorem localCocycle (ha : p ∈ a.source) (hb : p ∈ b.source) (hc : p ∈ c.source) :
    a p ∈ (change a c).source ∧
    a p ∈ ((change a b).trans (change b c)).source ∧
    (change b c) ∘ (change a b) =ᶠ[𝓝 (a p)] change a c := by
  refine ⟨overlap ha hc, ⟨overlap ha hb, ?_⟩, ?_⟩
  · change change a b (a p) ∈ (change b c).source
    rw [changePoint ha]
    exact overlap hb hc
  · have h : a.symm (a p) ∈ b.source := by rw [a.left_inv ha]; exact hb
    have he := (a.continuousAt_symm (a.map_source ha)).eventually (b.eventually_left_inverse h)
    exact he.mono (fun _ eq => congrArg c eq)

end Topological

variable {E F : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E]
  [NormedAddCommGroup F] [NormedSpace ℝ F] {a b c : OpenPartialHomeomorph M E}

theorem derivativeCocycle (ha : p ∈ a.source) (hb : p ∈ b.source) (hc : p ∈ c.source)
    (hab : DifferentiableAt ℝ (change a b) (a p))
    (hbc : DifferentiableAt ℝ (change b c) (b p)) :
    fderiv ℝ (change a c) (a p) =
      (fderiv ℝ (change b c) (b p)).comp (fderiv ℝ (change a b) (a p)) := by
  have hd : DifferentiableAt ℝ (change b c) (change a b (a p)) := by
    rw [changePoint ha]
    exact hbc
  rw [← (localCocycle ha hb hc).2.2.fderiv_eq, fderiv_comp _ hd hab, changePoint ha]

variable {t : OpenPartialHomeomorph E E} {x : E}

theorem inverseDerivative (hx : x ∈ t.source) (ht : DifferentiableAt ℝ t x)
    (hi : DifferentiableAt ℝ t.symm (t x)) :
    (fderiv ℝ t.symm (t x)).comp (fderiv ℝ t x) = ContinuousLinearMap.id ℝ E := by
  have he : t.symm ∘ t =ᶠ[𝓝 x] id := t.eventually_left_inverse hx
  rw [← fderiv_comp x hi ht, he.fderiv_eq, fderiv_id]

noncomputable def pullback (f : E → F) (x : E) (ω : F →L[ℝ] ℝ) : E →L[ℝ] ℝ :=
  ω.comp (fderiv ℝ f x)

theorem pairing (f : E → F) (x v : E) (ω : F →L[ℝ] ℝ) :
    pullback f x ω v = ω (fderiv ℝ f x v) := rfl

theorem naturality {f : E → F} {φ : F → ℝ}
    (hf : DifferentiableAt ℝ f x) (hφ : DifferentiableAt ℝ φ (f x)) :
    pullback f x (fderiv ℝ φ (f x)) = fderiv ℝ (φ ∘ f) x :=
  (fderiv_comp x hφ hf).symm

theorem pullbackCocycle (ha : p ∈ a.source) (hb : p ∈ b.source) (hc : p ∈ c.source)
    (hab : DifferentiableAt ℝ (change a b) (a p))
    (hbc : DifferentiableAt ℝ (change b c) (b p)) (ω : E →L[ℝ] ℝ) :
    pullback (change a b) (a p) (pullback (change b c) (b p) ω) =
      pullback (change a c) (a p) ω := by
  unfold pullback
  rw [ContinuousLinearMap.comp_assoc, derivativeCocycle ha hb hc hab hbc]

theorem pullbackInverse (hx : x ∈ t.source) (ht : DifferentiableAt ℝ t x)
    (hi : DifferentiableAt ℝ t.symm (t x)) (ω : E →L[ℝ] ℝ) :
    pullback t x (pullback t.symm (t x) ω) = ω := by
  unfold pullback
  rw [ContinuousLinearMap.comp_assoc, inverseDerivative hx ht hi]
  rfl

theorem pullbackReverse (hx : x ∈ t.source) (ht : DifferentiableAt ℝ t x)
    (hi : DifferentiableAt ℝ t.symm (t x)) (ω : E →L[ℝ] ℝ) :
    pullback t.symm (t x) (pullback t x ω) = ω := by
  have ht' : DifferentiableAt ℝ t.symm.symm (t.symm (t x)) := by
    rw [t.left_inv hx]
    exact ht
  have eq := pullbackInverse (t := t.symm) (t.map_source hx) hi ht' ω
  rw [t.left_inv hx] at eq
  exact eq

/-- A scalar level-set regularity test is independent of a differentiable chart
with differentiable inverse at the point. -/
theorem regularityInChart (hx : x ∈ t.source) (ht : DifferentiableAt ℝ t x)
    (hi : DifferentiableAt ℝ t.symm (t x)) {φ : E → ℝ}
    (hφ : DifferentiableAt ℝ φ (t x)) :
    fderiv ℝ (φ ∘ t) x ≠ 0 ↔ fderiv ℝ φ (t x) ≠ 0 := by
  rw [← naturality ht hφ]
  constructor
  · intro h hz
    rw [hz] at h
    exact h rfl
  · intro h hz
    have eq := pullbackReverse hx ht hi (fderiv ℝ φ (t x))
    rw [hz] at eq
    exact h eq.symm

section Orientation

variable [FiniteDimensional ℝ E]

noncomputable def jacobian [FiniteDimensional ℝ F] (f : F → F) (y : F) : ℝ :=
  LinearMap.det (fderiv ℝ f y).toLinearMap

theorem reciprocal (hx : x ∈ t.source) (ht : DifferentiableAt ℝ t x)
    (hi : DifferentiableAt ℝ t.symm (t x)) :
    jacobian t.symm (t x) * jacobian t x = 1 := by
  unfold jacobian
  rw [← LinearMap.det_comp, ← ContinuousLinearMap.toLinearMap_comp,
    inverseDerivative hx ht hi]
  exact LinearMap.det_id

theorem nonsingular (hx : x ∈ t.source) (ht : DifferentiableAt ℝ t x)
    (hi : DifferentiableAt ℝ t.symm (t x)) : jacobian t x ≠ 0 := by
  intro zero
  have eq := reciprocal hx ht hi
  rw [zero, mul_zero] at eq
  exact zero_ne_one eq

theorem inverseOrientation (hx : x ∈ t.source) (ht : DifferentiableAt ℝ t x)
    (hi : DifferentiableAt ℝ t.symm (t x)) :
    0 < jacobian t.symm (t x) ↔ 0 < jacobian t x := by
  have pos : 0 < jacobian t.symm (t x) * jacobian t x := by
    rw [reciprocal hx ht hi]
    exact zero_lt_one
  rcases mul_pos_iff.mp pos with ⟨a, b⟩ | ⟨a, b⟩
  · exact ⟨fun _ => b, fun _ => a⟩
  · exact ⟨fun h => (a.not_gt h).elim, fun h => (b.not_gt h).elim⟩

theorem jacobianCocycle (ha : p ∈ a.source) (hb : p ∈ b.source) (hc : p ∈ c.source)
    (hab : DifferentiableAt ℝ (change a b) (a p))
    (hbc : DifferentiableAt ℝ (change b c) (b p)) :
    jacobian (change a c) (a p) = jacobian (change b c) (b p) * jacobian (change a b) (a p) := by
  unfold jacobian
  rw [derivativeCocycle ha hb hc hab hbc, ContinuousLinearMap.toLinearMap_comp,
    LinearMap.det_comp]

/-- At a point, the composite preserves orientation exactly when both signs agree and are nonzero. -/
theorem orientation (ha : p ∈ a.source) (hb : p ∈ b.source) (hc : p ∈ c.source)
    (hab : DifferentiableAt ℝ (change a b) (a p))
    (hbc : DifferentiableAt ℝ (change b c) (b p)) :
    0 < jacobian (change a c) (a p) ↔
      0 < jacobian (change b c) (b p) ∧ 0 < jacobian (change a b) (a p) ∨
      jacobian (change b c) (b p) < 0 ∧ jacobian (change a b) (a p) < 0 := by
  rw [jacobianCocycle ha hb hc hab hbc, mul_pos_iff]

end Orientation

/-- Reflection is a genuine transition between two charts of the real line. -/
noncomputable def reflected : OpenPartialHomeomorph ℝ ℝ :=
  change (OpenPartialHomeomorph.refl ℝ) (Homeomorph.neg ℝ).toOpenPartialHomeomorph

theorem reflectedDerivative (r : ℝ) :
    fderiv ℝ reflected r = -(ContinuousLinearMap.id ℝ ℝ) := by
  change fderiv ℝ (-id : ℝ → ℝ) r = _
  rw [fderiv_neg, fderiv_id]

/-- A raw coordinate and an untransformed unit component fail to be scalar invariants. -/
theorem coordinateFailure :
    1 ∈ reflected.source ∧ reflected 1 ≠ 1 ∧ jacobian reflected 1 = -1 ∧
    pullback reflected 1 (ContinuousLinearMap.id ℝ ℝ) 1 ≠ 1 := by
  refine ⟨⟨Set.mem_univ _, Set.mem_univ _⟩, ?_, ?_, ?_⟩
  · change -(1 : ℝ) ≠ 1
    norm_num
  · unfold jacobian
    rw [reflectedDerivative]
    change LinearMap.det (-LinearMap.id : ℝ →ₗ[ℝ] ℝ) = -1
    rw [← neg_one_smul ℝ (LinearMap.id : ℝ →ₗ[ℝ] ℝ), LinearMap.det_smul, LinearMap.det_id,
        Module.finrank_self]
    norm_num
  · rw [pairing, reflectedDerivative]
    norm_num

/-- Expressing the scalar field in the new coordinates restores its differential. -/
theorem reflectedScalar (r : ℝ) :
    pullback reflected r (fderiv ℝ reflected (reflected r)) = ContinuousLinearMap.id ℝ ℝ := by
  have hd : Differentiable ℝ reflected := differentiable_id.fun_neg
  rw [naturality (hd r) (hd (reflected r))]
  have inv : reflected ∘ reflected = id := by
    funext x
    exact neg_neg x
  rw [inv, fderiv_id]

section Bridge

variable {X Y : Type} [NormedAddCommGroup X] [NormedSpace ℝ X]
  [NormedAddCommGroup Y] [NormedSpace ℝ Y]

noncomputable abbrev reals : Tangent.Scalars := ⟨ℝ, 0, (· + ·), (· * ·)⟩

abbrev Observable (X : Type) [NormedAddCommGroup X] [NormedSpace ℝ X] :=
  {φ : X → ℝ // Differentiable ℝ φ}

noncomputable def observations (X : Type) [NormedAddCommGroup X] [NormedSpace ℝ X] :
    Tangent.Space reals where
  Point := X
  Obs := Observable X
  value x φ := φ.val x
  const k := ⟨Function.const X k, differentiable_const k⟩
  add φ ψ := ⟨φ.val + ψ.val, φ.property.add ψ.property⟩
  mul φ ψ := ⟨φ.val * ψ.val, φ.property.mul ψ.property⟩
  evalConst _ _ := rfl
  evalAdd _ _ _ := rfl
  evalMul _ _ _ := rfl

/-- A directional derivative realizes the core derivation laws on differentiable observables. -/
noncomputable def directional (x v : X) : Tangent.Vector (observations X) x where
  act φ := fderiv ℝ φ.val x v
  constant k := by
    change fderiv ℝ (Function.const X (k : ℝ)) x v = 0
    rw [fderiv_const]
    rfl
  additive φ ψ := by
    change fderiv ℝ (φ.val + ψ.val) x v = fderiv ℝ φ.val x v + fderiv ℝ ψ.val x v
    rw [fderiv_add (φ.property x) (ψ.property x)]
    rfl
  linear k ψ := by
    change fderiv ℝ (fun y => (k : ℝ) * ψ.val y) x v = (k : ℝ) * fderiv ℝ ψ.val x v
    rw [fderiv_const_mul (ψ.property x) k]
    rfl
  leibniz φ ψ := by
    change fderiv ℝ (φ.val * ψ.val) x v =
      φ.val x * fderiv ℝ ψ.val x v + fderiv ℝ φ.val x v * ψ.val x
    rw [fderiv_mul (φ.property x) (ψ.property x)]
    simp [mul_comm]

noncomputable def observationMap (f : X → Y) (hf : Differentiable ℝ f) :
    Tangent.Map (observations X) (observations Y) where
  run := f
  pull φ := ⟨φ.val ∘ f, φ.property.comp hf⟩
  atPoint _ _ := rfl
  constants _ := rfl
  additive _ _ := rfl
  product _ _ := rfl

theorem pushNaturality {f : X → Y} (hf : Differentiable ℝ f) (x v : X) (φ : Observable Y) :
    (Tangent.push (observationMap f hf) (directional x v)).act φ =
      (directional (f x) (fderiv ℝ f x v)).act φ := by
  change fderiv ℝ (φ.val ∘ f) x v = fderiv ℝ φ.val (f x) (fderiv ℝ f x v)
  rw [← naturality (hf x) (φ.property (f x))]
  rfl

/-- Apply the core composition law to two actual differentiable maps. -/
theorem pushChain {Z : Type} [NormedAddCommGroup Z] [NormedSpace ℝ Z]
    {f : X → Y} {g : Y → Z} (hf : Differentiable ℝ f) (hg : Differentiable ℝ g)
    (x v : X) (φ : Observable Z) :
    (Tangent.push (Tangent.thenMap (observationMap f hf) (observationMap g hg))
      (directional x v)).act φ =
      (directional (g (f x)) (fderiv ℝ g (f x) (fderiv ℝ f x v))).act φ := by
  refine (Tangent.chain (observationMap f hf) (observationMap g hg) (directional x v) φ).symm.trans ?_
  exact (pushNaturality hf x v ((observationMap g hg).pull φ)).trans
    (pushNaturality hg (f x) (fderiv ℝ f x v) φ)

end Bridge

end NyeStack.Charts
```
