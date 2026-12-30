# IntakeObservation

```lean
import Mathlib.CategoryTheory.Category.Preorder

open CategoryTheory

namespace NyeStack.Intake

universe u v w

/-- Each arrow carries a witness for a bound. Its image retains only the inequality. -/
def orderedValue {C : Type u} [Category.{v} C] {D : Type w} [PartialOrder D]
    (value : C → D) (step : ∀ {X Y : C}, (X ⟶ Y) → value X ≤ value Y) : C ⥤ D where
  obj := value
  map f := homOfLE (step f)
  map_id _ := Subsingleton.elim _ _
  map_comp _ _ := Subsingleton.elim _ _

/-- Each direction suffices for one inequality. The witnesses need not be inverse. -/
theorem mutualValue {C : Type u} [Category.{v} C] {D : Type w} [PartialOrder D]
    (F : C ⥤ D) {X Y : C} (f : X ⟶ Y) (g : Y ⟶ X) : F.obj X = F.obj Y :=
  le_antisymm (leOfHom (F.map f)) (leOfHom (F.map g))

/-- Equal scores with a forward arrow alone cannot reconstruct the reverse arrow. -/
theorem constantScoreGap :
    ∃ F : ℕ ⥤ ℕ, F.obj 0 = F.obj 1 ∧ Nonempty ((0 : ℕ) ⟶ 1) ∧ IsEmpty ((1 : ℕ) ⟶ 0) :=
  ⟨orderedValue (fun _ : ℕ => (0 : ℕ)) (fun _ => le_rfl), rfl,
    ⟨homOfLE (Nat.zero_le 1)⟩, ⟨fun f => Nat.not_succ_le_zero 0 (leOfHom f)⟩⟩

end NyeStack.Intake
```
