import Capability
import EngineRead

/-! Residual methods over a receiver's own evidence family. Construction order
is oldest argument first. A wire adapter for a newest-first calculus reverses
the outer telescope once, without permuting constructor children. -/
namespace NyeStack.Telescope
open EngineRead
set_option genInjectivity false

variable {J : Type} {E : J → Type}

/-- The next question can depend on the actual value of the previous answer. -/
inductive Ports (E : J → Type) : Type 1 where
  | done
  | ask (j : J) (next : E j → Ports E)

def Args : Ports E → Type
  | .done => Unit
  | .ask j next => (a : E j) × Args (next a)

def questions : (p : Ports E) → Args p → List J
  | .done, _ => []
  | .ask j next, xs => j :: questions (next xs.1) xs.2

/-- A plan may introduce new premises. Values for the old ones share a
single environment. They can be repeated, reordered or derived by a proof. -/
structure Plan (required residual : Ports E) where
  values : Args residual → Args required

structure Law (p : Ports E) where
  target : Args p → J
  apply : (a : Args p) → E (target a)

variable {p q r s : Ports E}

def identity (p : Ports E) : Plan p p := ⟨id⟩

def compose (f : Plan p q) (g : Plan q r) : Plan p r :=
  ⟨fun xs => f.values (g.values xs)⟩

def specialize (l : Law p) (f : Plan p q) : Law q :=
  ⟨fun xs => l.target (f.values xs), fun xs => l.apply (f.values xs)⟩

theorem left (f : Plan p q) : compose (identity p) f = f := rfl
theorem right (f : Plan p q) : compose f (identity q) = f := rfl
theorem assoc (f : Plan p q) (g : Plan q r) (h : Plan r s) :
    compose (compose f g) h = compose f (compose g h) := rfl
theorem stages (l : Law p) (f : Plan p q) (g : Plan q r) :
    specialize (specialize l f) g = specialize l (compose f g) := rfl

theorem occurrences (f : Plan p q) (g : Plan q r) (xs : Args r) :
    questions p ((compose f g).values xs) = questions p (f.values (g.values xs)) := rfl

/-- Introduce one actual answer, retaining the exact obligations it determines. -/
def give {j : J} {next : E j → Ports E} (x : E j) :
    Plan (.ask j next) (next x) := ⟨fun xs => ⟨x,xs⟩⟩

def finish (law : Law (.done : Ports E)) : E (law.target ()) := law.apply ()

theorem independentUse {j : J} {next : E j → Ports E} (l : Law (.ask j next))
    (x : E j) (later : Args (next x)) :
    (specialize l (give x)).apply later = l.apply ⟨x,later⟩ := rfl

/-- Every invocation projects to the original A1 receiver contract. -/
def receiver (l : Law p) : Spec where
  Input := Args p
  pre _ := True
  Out a := E (l.target a)
  post a y := y = l.apply a

def invoke (l : Law p) : (receiver l).Method := fun a => ⟨l.apply a.val,rfl⟩

def reduce (l : Law p) (f : Plan p q) :
    Spec.Reduction (receiver l) (receiver (specialize l f)) where
  ask a := ⟨f.values a.val,True.intro⟩
  recover _ y := y

theorem throughA1 (l : Law p) (f : Plan p q) (g : Plan q r) :
    ((reduce l f).thenDo (reduce (specialize l f) g)).run (invoke l) =
      invoke (specialize l (compose f g)) := rfl

/-- The owner interprets every answer, including those fixed by earlier stages.
Visibility or a matching row alone cannot inhabit the requested evidence type. -/
structure Cut (E : J → Type) where
  dead : List Nat
  rows : List Row
  want : (j : J) → E j → Selection
  seen : (j : J) → E j → Selection
  grant : (j : J) → E j → Bool
  interprets : (j : J) → E j → Row → Prop

def Allowed (c : Cut E) (j : J) (x : E j) : Prop :=
  Eligible (c.want j x) (c.seen j x) (c.grant j x) c.dead c.rows ∧
    c.interprets j x (c.seen j x).row

def Ready (c : Cut E) : (ps : Ports E) → Args ps → Prop
  | .done, _ => True
  | .ask j next, xs => Allowed c j xs.1 ∧ Ready c (next xs.1) xs.2

def pins (c : Cut E) : (ps : Ports E) → Args ps → List Nat
  | .done, _ => []
  | .ask j next, xs => (c.seen j xs.1).row.version :: pins c (next xs.1) xs.2

theorem allLive (c : Cut E) (ps : Ports E) (xs : Args ps) (ok : Ready c ps xs) :
    ∀ v ∈ pins c ps xs, Derives c.dead c.rows v := by
  induction ps with
  | done => exact fun _ h => nomatch h
  | ask j next ih =>
    change Allowed c j xs.1 ∧ Ready c (next xs.1) xs.2 at ok
    intro v member
    change v ∈ (c.seen j xs.1).row.version :: pins c (next xs.1) xs.2 at member
    cases member with
    | head =>
      have eligible := ok.1.1
      rw [← eligible.1]
      exact eligible.2.2.2.2
    | tail _ h => exact ih xs.1 xs.2 ok.2 _ h

/-- Revalidate the expanded input, even if the residual has no open variables.
The law itself and the validity of its plan remain receiver obligations. -/
def deliver (c : Cut E) (l : Law p) (f : Plan p q) (a : Args q)
    (ok : Ready c p (f.values a)) :
    {x : E ((specialize l f).target a) // x = l.apply (f.values a) ∧
      ∀ v ∈ pins c p (f.values a), Derives c.dead c.rows v} :=
  ⟨(specialize l f).apply a,rfl,allLive c p (f.values a) ok⟩

theorem cannotHide (c : Cut E) (f : Plan p q) (a : Args q)
    (bad : ∃ v ∈ pins c p (f.values a), ¬ Derives c.dead c.rows v) :
    ¬ Ready c p (f.values a) := by
  obtain ⟨v,t,h⟩ := bad
  exact fun ok => h (allLive c p (f.values a) ok v t)

end NyeStack.Telescope
