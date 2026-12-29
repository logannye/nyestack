import Extraction

/-! The observer records every input read and literal push, in execution order.
    It does not observe arithmetic steps, their duration or the host machine. -/
namespace NyeStack.TraceCompilation
set_option genInjectivity false
open Semantics Extraction

inductive Event where
  | get
  | constant (n : Nat)

abbrev Log := List Event

def observe : Term → Log → Log
  | .input, k => .get :: k
  | .lit n, k => .constant n :: k
  | .bin _ l r, k => observe l (observe r k)

def events : Code → Log
  | [] => []
  | .push n :: k => .constant n :: events k
  | .read :: k => .get :: events k
  | .use _ :: k => events k

theorem ordered (t : Term) (k : Code) :
    events (emit t k) = observe t (events k) := by
  induction t generalizing k with
  | input => rfl
  | lit => rfl
  | bin _ _ _ l r =>
    rw [emit,l,r]
    rfl

/-- Successful execution includes the trace. Failed execution has no such receipt. -/
def behavior (x : Nat) (words : List Nat) : Option (Nat × Log) :=
  match execute x words, decode words with
  | some n, some k => some (n, events k)
  | none, _ => none
  | some _, none => none

theorem compiled (x : Nat) (t : Term) :
    behavior x (compile t) = some (eval x t,observe t []) := by
  unfold behavior
  rw [executeCompiled,compile,roundTrip]
  exact congrArg (fun tr => some (eval x t,tr)) (ordered t [])

theorem defined {x y : Nat} {t : Term} (h : Derives x t y) :
    behavior x (compile t) = some (y,observe t []) :=
  (exactResult.mp h) ▸ compiled x t

/-- A compiled program returns exactly the source result paired with its ordered observations. -/
theorem iffTrace (x : Nat) (t : Term) (y : Nat) (l : Log) :
    behavior x (compile t) = some (y, l) ↔ Derives x t y ∧ l = observe t [] := by
  constructor
  · intro h
    have pair : (eval x t, observe t []) = (y, l) :=
      Option.some.inj ((compiled x t).symm.trans h)
    have success : execute x (compile t) = some y :=
      (executeCompiled x t).trans (congrArg some (congrArg Prod.fst pair))
    exact ⟨(corresponds t x y).mp success, (congrArg Prod.snd pair).symm⟩
  · intro h
    rw [h.2]
    exact defined h.1

/-- At input 3, swapping the pushes preserves the sum but changes the first event. -/
theorem wrongOrder :
    execute 3 [0,7,1] = execute 3 [7,0,1] ∧
    behavior 3 [0,7,1] ≠ behavior 3 [7,0,1] := by
  refine ⟨rfl,?_⟩
  intro eq
  have first : Event.get = .constant 2 :=
    congrArg (fun o => match o with
      | some (_,a::_) => a
      | some (_,[]) => Event.get
      | none => Event.get) eq
  nomatch first

end NyeStack.TraceCompilation
