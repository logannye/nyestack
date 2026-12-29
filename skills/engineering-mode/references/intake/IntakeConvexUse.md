# IntakeConvexUse

```lean
import IntakeTriangle

open NyeStack.Intake.LinearCertificate

-- One row, used twice, at scale four. The bound applies to every real input.
theorem IntakeTarget.duplicateRow (x : ℝ) (hx : 0 ≤ x) (hb : 2 * x ≤ 1) : x ≤ 1 / 2 := by
  have feasible : Feasible (fun _ _ : Unit => ((2 : ℤ) : ℝ))
      (fun _ => ((1 : ℤ) : ℝ)) (fun _ => x) := by
    exact ⟨fun _ => hx, fun _ => by simpa using hb⟩
  have bound := listBound (A := fun _ _ : Unit => 2) (b := fun _ => 1)
    (c := fun _ => 1) [(), ()] (by decide : 0 < 4) (fun _ => by decide) feasible
  norm_num at bound
  exact bound
```
