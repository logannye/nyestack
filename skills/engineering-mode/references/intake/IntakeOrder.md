# IntakeOrder

```lean
import IntakeSymmetry
import Mathlib.Order.FixedPoints

namespace NyeStack.Intake

open NyeStack.InvariantTransfer

/-- The native intersection of pre-fixed regions agrees with the lattice construction. -/
theorem agreeLeast {X : Type} (f : (X → Prop) →o (X → Prop)) :
    f.lfp = FixedPoints.lfp f := by
  apply le_antisymm
  · exact f.lfp_le (FixedPoints.leastClosed f (fun h => f.monotone h))
  · exact FixedPoints.induct f _ f.map_lfp.le

def stateOperator {X : Type} (m : System X) : (X → Prop) →o (X → Prop) where
  toFun := FixedPoints.step m.start m.move
  monotone' := fun _ _ h => FixedPoints.stepMono m.start m.move h

theorem leastReachable {X : Type} (m : System X) :
    IsLeast (Function.fixedPoints (stateOperator m)) (reachable m) := by
  have h := (stateOperator m).isLeast_lfp
  rw [agreeLeast] at h
  exact h

/-- Recompute the projected region using either fixed-point interface. -/
theorem coverLeast {X Y L : Type} {q : X → Y} {e : X → L → X → Prop}
    {r : Y → L → Y → Prop} (h : EventCover q e r) (p : X → Prop) (b : Y) :
    (stateOperator (EventCover.system r (EventCover.image q p))).lfp b ↔
      ∃ x, (stateOperator (EventCover.system e p)).lfp x ∧ q x = b := by
  simp only [agreeLeast]
  exact h.reached p b

/-- Dropping monotonicity permits a Boolean region with no fixed point. -/
theorem noFixedComplement : ¬ ∃ p : Unit → Prop, (fun x => ¬p x) = p := by
  rintro ⟨p, eq⟩
  have e : (¬p ()) = p () := congrFun eq ()
  have h : ¬p () := fun v => (e.mpr v) v
  exact h (e.mp h)

end NyeStack.Intake
```
