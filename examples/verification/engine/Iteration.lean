import Improvement
import Rollout

/-! The second change saves charges without surrendering the new answer. -/
namespace NyeStack.Iteration
open Slate Rollout Improvement
set_option genInjectivity false

def first : Panel := {gain with proposed := cheaper.reference}

theorem eligibility : review [first,cheaper] = true := rfl

theorem twice : Series gain.roster 2 gain.reference cheaper.proposed := by
  have a := ((independent _).mp eligibility).2
  have one := a first (.head _)
  have two := a cheaper (.tail _ (.head _))
  exact .advance (m := .cost) (extra := 3)
    (.advance (m := .answers) (extra := 0) (.start one.2.2.1) one) two

theorem endpoints :
    Keeps cheaper.proposed gain.reference ∧
    rank gain.roster cheaper.proposed + 2 ≤ rank gain.roster gain.reference :=
  descent _ _ _ _ twice

theorem costsMore :
    (totals first.reference).paid < (totals first.proposed).paid ∧
    rank first.roster first.proposed < rank first.roster first.reference :=
  ⟨by decide, lower first ((criterion _).mp rfl)⟩

theorem cannotUndo {n : Nat} :
    ¬Series gain.roster n cheaper.proposed gain.reference := by
  intro back
  have bad := noLoss (descent _ _ _ _ back).1
  exact Nat.not_lt_of_ge bad (by decide)

theorem sameAnswerDifferentBill :
    (totals first.proposed).answered = (totals cheaper.proposed).answered ∧
    first.proposed ≠ cheaper.proposed := by
  refine ⟨rfl,fun h => ?_⟩
  have b := congrArg (fun rs => (totals rs).paid) h
  exact Nat.ne_of_lt (show (totals cheaper.proposed).paid < (totals first.proposed).paid by decide) b.symm

end NyeStack.Iteration
