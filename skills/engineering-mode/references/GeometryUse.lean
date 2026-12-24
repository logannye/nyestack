import DiskPack
import Presented
import Quadratic

/-!
A contact arrangement, the extension with parameter minus four
and a unit fiber. All three use the same assumptions as the law
they specialize, including ambient geometry and arithmetic.
-/
namespace NyeStack.GeometryUse
set_option genInjectivity false
open DiskPack TwoExtension Quadratic
variable {X : Type}

theorem touch (M : Plane X) : Packing M (4*unit) unit (row (3*unit)) :=
  sound M _ _ _ wallLoss.1

theorem negativeEven :
    ∃ s, Section (twist (.negSucc 3)) s :=
  (Presented.classification (.negSucc 3)).2.2.mpr ⟨2,rfl⟩

theorem unitFiber (s : Domain X) :
    (∀ x, square s x = s.one ↔ x = s.one ∨ x = s.neg s.one) ∧
    (Double s s.one ↔ two s = s.zero) := by
  obtain ⟨_,rootsHere,repeatHere,_⟩ := classify s s.one s.one (s.unit _)
  exact ⟨rootsHere,fun h => Or.elim (repeatHere.mp h) id (fun c => False.elim (s.nontrivial c)),
    fun h => repeatHere.mpr (.inl h)⟩

end NyeStack.GeometryUse
