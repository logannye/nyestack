# IntakeSafetyUse

```lean
import IntakeTraces

namespace IntakeTarget

open NyeStack NyeStack.InvariantTransfer NyeStack.Intake
open NyeStack.Intake.EventCover

/-- Endpoint correctness stated in terms of the original reachability operator. -/
theorem endpoints {X Y L : Type} (q : X → Y) (p : X → Prop)
    (e : X → L → X → Prop) (r : Y → L → Y → Prop)
    (send : ∀ x a z, e x a z → r (q x) a (q z))
    (receive : ∀ x a y, r (q x) a y → ∃ z, e x a z ∧ q z = y) (b : Y) :
    reachable ⟨fun y => ∃ x, p x ∧ q x = y,fun y y' => ∃ a, r y a y'⟩ b ↔
    ∃ x, reachable ⟨p,fun y y' => ∃ a, e y a y'⟩ x ∧ q x = b :=
  (show EventCover q e r from ⟨send,receive⟩).reached p b

/-- No assumed state correspondence beyond the group action and equivariance. -/
theorem symmetry {X L : Type} (G : Type) [Group G] [MulAction G X]
    (e : X → L → X → Prop) (x : X)
    (law : ∀ (g : G) s a t, e s a t → e (g • s) a (g • t)) :
    let q := fun s : X => Quotient.mk (MulAction.orbitRel G X) s
    (Cslib.LTS.mk e).traces x =
      (Cslib.LTS.mk (fun y a t => ∃ s z, q s = y ∧ e s a z ∧ q z = t)).traces (q x) :=
  OrbitReduction.orbitTraces G e law x

theorem customer (i : Bool) (v w : Nat)
    (h : [v,w] ∈ (machine Commit.replica).traces (i,none)) : w = v :=
  Commit.agreement i v [w] h w (.head [])

theorem accepted :
    [false,false] ∈ (machine Commit.replica).traces (false,none) :=
  ⟨(true,some false),Commit.twoIssuers false true false⟩

theorem rejected :
    [false,true] ∉ (machine Commit.replica).traces (false,none) :=
  Commit.conflicting

theorem sourceHistory (t : Semantics.Term) (xs : List Invocations.Call) :
    xs ∈ (machine Invocations.target).traces (Extraction.compile t) ↔
      xs ∈ (machine Invocations.source).traces t := by
  rw [Invocations.histories]

theorem noStateErasure :
    ¬EventCover erase oneShot (imageEdge erase oneShot) :=
  EventCover.missingLift

theorem spurious :
    [(),()] ∈ (machine (imageEdge erase oneShot)).traces () ∧
      [(),()] ∉ (machine oneShot).traces false :=
  EventCover.spuriousWord

theorem noPositionDecoder : ¬∃ q : Unit → Bool, ∀ s, q (erase s) = s :=
  EventCover.markedBit

theorem logMatters :
    Extraction.execute 3 [0,7,1] = Extraction.execute 3 [7,0,1] ∧
      (machine Invocations.target).traces [0,7,1] ≠ (machine Invocations.target).traces [7,0,1] :=
  Invocations.resultInsufficient

end IntakeTarget
```
