# IntakeConcentrationUse

```lean
import IntakeReusedSeed

open NyeStack.Intake ProbabilityTheory

theorem IntakeTarget.marginalsInsufficient : (∀ i, HasLaw (ReusedSeed.draws i) ReusedSeed.fair ReusedSeed.fair) ∧
    ¬ iIndepFun ReusedSeed.draws ReusedSeed.fair :=
  ⟨ReusedSeed.sameLaw, ReusedSeed.dependent⟩
```
