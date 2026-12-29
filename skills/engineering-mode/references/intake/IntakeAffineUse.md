# IntakeAffineUse

```lean
import IntakeFoundations

open CategoryTheory AlgebraicGeometry NyeStack.Intake

namespace IntakeTarget

universe u

theorem globalFunctions (R : CommRingCat.{u}) :
    Nonempty (Γ(Spec R, ⊤) ≃+* R) :=
  ⟨affineSections R⟩

/-- The reconstructed map is unique among all maps with the requested observation. -/
theorem uniqueMap (R S : CommRingCat.{u}) (a : Γ(Spec R, ⊤) ⟶ Γ(Spec S, ⊤)) :
    ∃! f : R ⟶ S, (Spec.map f).appTop = a := by
  refine ⟨recoverRingMap (R := R) (S := S) a, spec_recoverRingMap a, ?_⟩
  intro g hg
  exact (affineDetectsMaps _ _).mp (hg.trans (spec_recoverRingMap a).symm)

/-- The native decoder consumes the small-universe specialization. -/
theorem decodedMap (R S : CommRingCat.{0}) (f : R ⟶ S) :
    (affineSectionDecoder R S).run (Spec.map f).appTop = f :=
  (affineSectionDecoder R S).valid f trivial

end IntakeTarget
```
