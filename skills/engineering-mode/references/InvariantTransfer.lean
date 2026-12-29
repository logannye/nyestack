import Abstraction

/-! Safety travels through forward simulations. No reflection of reachability is required. -/
namespace NyeStack.InvariantTransfer
set_option genInjectivity false
open FixedPoints Abstraction

structure System (X : Type) where
  start : X → Prop
  move : X → X → Prop

variable {X Y Z : Type}

def reachable (m : System X) := lfp (step m.start m.move)

structure Simulation (m : System X) (n : System Y) (view : X → Y) : Prop where
  initial : ∀ x, m.start x → n.start (view x)
  forward : ∀ x y, m.move x y → n.move (view x) (view y)

variable {m : System X} {n : System Y} {r : System Z} {u : X → Y} {v : Y → Z}

theorem compose (a : Simulation m n u) (b : Simulation n r v) :
    Simulation m r (fun x => v (u x)) where
  initial x h := b.initial _ (a.initial x h)
  forward x y h := b.forward _ _ (a.forward x y h)

theorem startReached (m : System X) (x : X) (h : m.start x) : reachable m x :=
  leastClosed _ (stepMono m.start m.move) x (.inl h)

theorem nextReached (m : System X) (x y : X) (h : reachable m x) (e : m.move x y) :
    reachable m y :=
  leastClosed _ (stepMono m.start m.move) y (.inr ⟨x,h,e⟩)

/-- A simulation and an inductive region on its codomain bound all concrete executions. -/
theorem transport (a : Simulation m n u) (safe : Y → Prop)
    (base : ∀ y, n.start y → safe y)
    (closed : ∀ y z, safe y → n.move y z → safe z) :
    ∀ x, reachable m x → safe (u x) := by
  let c := project u
  let f := step m.start m.move
  have cover : Sub (best c f safe) safe := by
    refine (c.adjoint (f (c.gamma safe)) safe).mpr ?_
    intro x hx
    cases hx with
    | inl h => exact base _ (a.initial _ h)
    | inr h =>
      obtain ⟨y,hy,e⟩ := h
      exact closed _ _ hy (a.forward _ _ e)
  exact invariant c f _ (bestSound c f) safe cover

theorem trace (a : Simulation m n u) (x : X) :
    reachable m x → reachable n (u x) :=
  transport a (reachable n) (startReached n) (nextReached n) x

/-- A symmetric law needs a genuine reverse simulation and recovery of the state. -/
theorem reflect (a : Simulation m n u) (back : Y → X)
    (b : Simulation n m back) (left : ∀ x, back (u x) = x) (x : X) :
    reachable m x ↔ reachable n (u x) :=
  ⟨trace a x,fun h => left x ▸ trace b _ h⟩

def still : System Bool := ⟨fun x => x = false,fun x y => y = x⟩
def forgotten : System Unit := ⟨fun _ => True, fun _ _ => True⟩
def erase (_ : Bool) := ()

/-- A quotient that identifies two states preserves safety only for compatible observations. -/
theorem lost : Simulation still forgotten erase ∧
    reachable forgotten (erase true) ∧ ¬reachable still true := by
  refine ⟨⟨fun _ _ => trivial, fun _ _ _ => trivial⟩,startReached forgotten _ trivial,?_⟩
  intro h
  have same : Simulation still still id := ⟨fun _ a => a,fun _ _ e => e⟩
  exact Bool.false_ne_true (transport same (fun x => x = false)
    (fun _ a => a) (fun _ _ s e => Eq.trans e s) true h).symm

end NyeStack.InvariantTransfer
