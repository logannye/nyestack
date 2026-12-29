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

namespace NyeStack.Intake
open InvariantTransfer EventCover

/-- An edge from a different representative cannot be taken from the initial state. -/
theorem spuriousEndpoint :
    let p := fun s : Bool × Bool => s = (false, false)
    let e := fun s : Bool × Bool => fun _ : Unit => fun t : Bool × Bool =>
      s = (false, true) ∧ t = (true, false)
    let q := fun s : Bool × Bool => s.1
    reachable (system (imageEdge q e) (image q p)) true ∧
    ¬ ∃ x, reachable (system e p) x ∧ q x = true := by
  intro p e q
  constructor
  · refine nextReached _ false true (startReached _ false ?_) ?_
    · exact ⟨(false, false), rfl, rfl⟩
    · exact ⟨(), (false, true), (true, false), rfl, ⟨rfl, rfl⟩, rfl⟩
  · rintro ⟨x, hx, hq⟩
    have stable : FixedPoints.Sub (FixedPoints.step p (system e p).move p) p := by
      rintro _ (hy | ⟨_, hz, _, h, _⟩)
      · exact hy
      · have bad : (false, false) = (false, true) := Eq.trans (Eq.symm hz) h
        exact False.elim (Bool.false_ne_true (congrArg Prod.snd bad))
    have hx' : x = (false, false) := FixedPoints.induct _ p stable x hx
    exact Bool.false_ne_true ((congrArg q hx').symm.trans hq)

end NyeStack.Intake
```
