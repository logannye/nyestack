# IntakeFoundations

```lean
import Observation
import Mathlib.Algebra.Homology.HomologySequenceLemmas
import Mathlib.AlgebraicGeometry.Scheme
import Mathlib.CategoryTheory.Types.Basic

/-! Equality through naturality squares, applied to connecting maps and affine sections. -/

open CategoryTheory

noncomputable section

namespace NyeStack.Intake

/-- In two commuting squares with the same vertical arrows, the top arrows agree
exactly when the bottom arrows agree. Each direction needs only one cancellation. -/
theorem squareEquality {C : Type*} [Category* C] {X Y X' Y' : C}
    {f g : X ⟶ Y} {f' g' : X' ⟶ Y'} (e : X ⟶ X') (m : Y ⟶ Y')
    [Epi e] [Mono m] (hf : f ≫ m = e ≫ f') (hg : g ≫ m = e ≫ g') :
    f = g ↔ f' = g' := by
  rw [← cancel_mono m, hf, hg, cancel_epi e]

section Homology

open HomologicalComplex.HomologySequence

variable {C ι : Type*} [Category* C] [Abelian C] {c : ComplexShape ι}
  {S T : ShortComplex (HomologicalComplex C c)}

/-- Every adjacent pair gives an exact six-term window. Vanishing of the connecting
map characterizes both the epi on its left and the mono on its right. -/
theorem exactWindow (hS : S.ShortExact) (i j : ι) (hij : c.Rel i j) :
    (composableArrows₅ hS i j hij).Exact ∧
    (Epi (HomologicalComplex.homologyMap S.g i) ↔ hS.δ i j hij = 0) ∧
    (Mono (HomologicalComplex.homologyMap S.f j) ↔ hS.δ i j hij = 0) :=
  ⟨composableArrows₅_exact hS i j hij, (hS.homology_exact₃ i j hij).epi_f_iff,
    (hS.homology_exact₁ i j hij).mono_g_iff⟩

/-- Compare different short exact sequences. Only the two indicated homology
maps need cancellation properties. No comparison isomorphism is assumed. -/
theorem epiIffMonoAfterComparison (φ : S ⟶ T) (hS : S.ShortExact) (hT : T.ShortExact)
    (i j : ι) (hij : c.Rel i j)
    [Epi (HomologicalComplex.homologyMap φ.τ₃ i)]
    [Mono (HomologicalComplex.homologyMap φ.τ₁ j)] :
    Epi (HomologicalComplex.homologyMap S.g i) ↔ Mono (HomologicalComplex.homologyMap T.f j) := by
  have hδ : hS.δ i j hij = 0 ↔ hT.δ i j hij = 0 :=
    squareEquality (g := 0) (g' := 0) (HomologicalComplex.homologyMap φ.τ₃ i)
      (HomologicalComplex.homologyMap φ.τ₁ j) (δ_naturality φ hS hT i j hij) (by simp)
  exact (exactWindow hS i j hij).2.1.trans (hδ.trans (exactWindow hT i j hij).2.2.symm)

/-- For nonnegative chain complexes the windows share three objects
and two internal arrows. The sequence ends with an epi onto degree zero. -/
theorem chainLongExact {A : ShortComplex (ChainComplex C ℕ)} (hA : A.ShortExact) :
    (∀ n : ℕ, (composableArrows₅ hA (n + 1) n (by simp)).Exact ∧
      (Epi (HomologicalComplex.homologyMap A.g (n + 1)) ↔
        Mono (HomologicalComplex.homologyMap A.f n))) ∧
    Epi (HomologicalComplex.homologyMap A.g 0) := by
  constructor
  · intro n
    have h := exactWindow hA (n + 1) n (by simp)
    exact ⟨h.1, h.2.1.trans h.2.2.symm⟩
  · have := hA.epi_g
    exact HomologicalComplex.epi_homologyMap_of_epi_of_not_rel A.g 0 (by simp)

end Homology

section Affine

open AlgebraicGeometry

universe u

variable {R S : CommRingCat.{u}}

/-- Recovery is an equivalence of rings, including addition, multiplication and unit. -/
def affineSections (R : CommRingCat.{u}) : Γ(Spec R, ⊤) ≃+* R :=
  (Scheme.ΓSpecIso R).commRingCatIsoToRingEquiv

/-- Spec and sections each reverse direction. Their composite detects equality. -/
theorem affineDetectsMaps (f g : R ⟶ S) :
    (Spec.map f).appTop = (Spec.map g).appTop ↔ f = g :=
  squareEquality (Scheme.ΓSpecIso R).hom (Scheme.ΓSpecIso S).hom
    (Scheme.ΓSpecIso_naturality f) (Scheme.ΓSpecIso_naturality g)

/-- Decode a ring map between global sections as a map of the defining rings. -/
def recoverRingMap (a : Γ(Spec R, ⊤) ⟶ Γ(Spec S, ⊤)) : R ⟶ S :=
  (Scheme.ΓSpecIso R).inv ≫ a ≫ (Scheme.ΓSpecIso S).hom

theorem recoverRingMap_spec (f : R ⟶ S) :
    recoverRingMap (R := R) (S := S) (Spec.map f).appTop = f := by
  unfold recoverRingMap
  rw [Scheme.ΓSpecIso_naturality, ← Category.assoc, Iso.inv_hom_id, Category.id_comp]

theorem spec_recoverRingMap (a : Γ(Spec R, ⊤) ⟶ Γ(Spec S, ⊤)) :
    (Spec.map (recoverRingMap (R := R) (S := S) a)).appTop = a := by
  rw [← cancel_mono (Scheme.ΓSpecIso S).hom, Scheme.ΓSpecIso_naturality]
  unfold recoverRingMap
  rw [← Category.assoc, Iso.hom_inv_id, Category.id_comp]

/-- Any map on the two rings of global sections has a unique preimage. -/
def affineSectionMaps (R S : CommRingCat.{u}) : (R ⟶ S) ≃ (Γ(Spec R, ⊤) ⟶ Γ(Spec S, ⊤)) where
  toFun f := (Spec.map f).appTop
  invFun := recoverRingMap (R := R) (S := S)
  left_inv := recoverRingMap_spec
  right_inv := spec_recoverRingMap (R := R) (S := S)

/-- The existing observation interface consumes the equivalence on small rings. -/
def affineSectionDecoder (R S : CommRingCat.{0}) :
    NyeStack.Observation.Decoder (NyeStack.Observation.exactTask
      (fun _ => True) (fun f : R ⟶ S => (Spec.map f).appTop) (fun f => f)) where
  run := (affineSectionMaps R S).symm
  valid f _ := (affineSectionMaps R S).symm_apply_apply f

end Affine

section Boundaries

open NyeStack.Observation

/-- Without a mono on the right, postcomposition can destroy all information. -/
theorem forgottenOutput :
    ∃ m : Bool ⟶ Unit, ¬ ∃ r, Works
      (exactTask (fun _ => True) (fun f : Unit ⟶ Bool => f ≫ m) (fun f => f)) r := by
  let m : Bool ⟶ Unit := TypeCat.ofHom (fun _ => ())
  let f : Unit ⟶ Bool := TypeCat.ofHom (fun _ => false)
  let g : Unit ⟶ Bool := TypeCat.ofHom (fun _ => true)
  refine ⟨m, separate f g trivial trivial ?_ ?_⟩
  · rfl
  · intro eq
    exact Bool.false_ne_true (congrArg (fun k : Unit ⟶ Bool => k ()) eq)

/-- Without an epi on the left, precomposition can miss the distinguishing input. -/
theorem missingInput :
    ∃ e : Unit ⟶ Bool, ¬ ∃ r, Works
      (exactTask (fun _ => True) (fun f : Bool ⟶ Bool => e ≫ f) (fun f => f)) r := by
  let e : Unit ⟶ Bool := TypeCat.ofHom (fun _ => false)
  let f : Bool ⟶ Bool := TypeCat.ofHom (fun _ => false)
  let g : Bool ⟶ Bool := 𝟙 Bool
  refine ⟨e, separate f g trivial trivial ?_ ?_⟩
  · rfl
  · intro eq
    exact Bool.false_ne_true (congrArg (fun k : Bool ⟶ Bool => k true) eq)

end Boundaries

end NyeStack.Intake
```
