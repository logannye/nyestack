import Tilt
import Gradient
import ScaleHold
/-!
Apply each law to fixed inputs. The score and accuracy share one law.
The token lists and the tolerance are preserved before checking.
-/
namespace NyeStack.LearningUse
set_option genInjectivity false
open Weighted Tilt Gradient ScaleHold

def weights (a : Nat) := 8^proxy a

theorem positive (a : Nat) : 0 < weights a := Nat.pow_pos (by decide : 0 < 8)

theorem samePolicy :
    expectation (law prior weights positive) proxy = (152,94) ∧
    expectation (law prior weights positive) good = (24,94) :=
  (normalized prior weights proxy good positive).2

theorem sameTokens :
    mean [[up],[down,down,down]] = mean [[up,down],[down,down]] ∧
    0 < (mean [[up,down],[down,down]]).2.2 :=
  repartition _ _ (List.Perm.refl _) (by decide)

theorem boundary :
    Within floorLoss 1480 4 7520 ∧ choose floorLoss rootLoss 1479 reserve = none ∧
    choose rootLoss floorLoss 1480 [] = none :=
  ⟨(eligible rootLoss floorLoss 1480 reserve false rfl).2 4 7520 (.head _),rfl,rfl⟩

end NyeStack.LearningUse
