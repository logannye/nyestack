import SharpRisk
import ChoiceGain

/-!
Three finite decisions. The meaning of an independent draw is fixed
before specialization. No evaluator may remove an unobserved mode,
substitute a boundary for a supremum or omit eligible purchases.
-/
namespace NyeStack.SamplingUse
set_option genInjectivity false
open Weighted Draws ChoiceGain

theorem uncommon (n : Nat) :
    hits 3 1 n + 3^n = 4^n ∧ hits 1 3 n + 1^n = 4^n :=
  ⟨mode skew (fun b => !b) n,mode skew (fun b => b) n⟩

theorem threshold :
    SharpRisk.Uniform RareLabel.strategy 1 3 5 243 2048 ∧
    ∀ L, ¬SharpRisk.Uniform L 1 3 4 1 8 :=
  ⟨(SharpRisk.minimax 1 3 5 (by decide) (by decide)).1,
    fun L => (SharpRisk.minimax 1 3 4 (by decide) (by decide)).2 L 1 8
      (by decide) (by decide)⟩

def buys := uniform pool (by decide)

theorem baseline :
    (expectation buys (ChoiceGain.score 10) = (39,3) ∧
      expectation buys (fun _ => ChoiceGain.score 10 22) = (39,3)) ∧
    (expectation buys (ChoiceGain.score 12) = (40,3) ∧
      expectation buys (fun _ => ChoiceGain.score 12 22) = (42,3)) :=
  ⟨gain pool (by decide) (ChoiceGain.score 10) (ChoiceGain.score 10 22),
    gain pool (by decide) (ChoiceGain.score 12) (ChoiceGain.score 12 22)⟩

end NyeStack.SamplingUse
