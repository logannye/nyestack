# IntakePrograms

```lean
import Std.Do.Triple.Basic
import Std.Tactic.BVDecide.LRAT.Checker

/-! Lift an LRAT refutation through a stateful program contract. -/

open Std.Do Std.Sat Std.Tactic.BVDecide

namespace NyeStack.Intake

/-- Every excluded source case must yield a satisfying assignment. Extra assignments
are harmless for this direction, and no assumption on the proof generator is needed. -/
theorem certificateExcludes {X : Type u} (bad : X → Prop) (encode : X → Nat → Bool)
    (formula : CNF Nat) (witness : Array LRAT.IntAction)
    (checked : LRAT.check witness formula = true)
    (cover : ∀ x, bad x → CNF.Sat (encode x) formula) : ∀ x, ¬ bad x :=
  fun x hx => CNF.unsat_iff_not_sat.mp (LRAT.check_sound witness formula checked) _ (cover x hx)

/-- Variables 0 and 1 stand for the source and destination observations.
Clause IDs 1, 2, 3 stand for the requested output, the implication and the input. -/
def signalCNF (target : Bool) : CNF Nat :=
  let e : CNF.Clause Nat := .empty
  let f : CNF Nat := .empty
  ((f.add (e.add 1 target)).add ((e.add 1 true).add 0 false)).add (e.add 0 true)

def signalCase (target seen saved : Bool) : Prop :=
  seen = true ∧ (seen = false ∨ saved = true) ∧ saved = target

/-- The encoding is exact for both polarities of the destination test. -/
theorem signalEncoding (v : Nat → Bool) (target : Bool) :
    CNF.Sat v (signalCNF target) ↔ signalCase target (v 0) (v 1) := by
  simp [signalCNF, signalCase]

def signalWitness : Array LRAT.IntAction := #[.addEmpty 4 #[3, 2, 1]]

theorem signalChecked : LRAT.check signalWitness (signalCNF false) = true := by
  decide_cbv

theorem signalPreserved (seen saved : Bool) (on : seen = true)
    (link : seen = false ∨ saved = true) : saved = true := by
  have safe := certificateExcludes (fun v : Nat → Bool => signalCase false (v 0) (v 1))
    id (signalCNF false) signalWitness signalChecked (fun v => (signalEncoding v false).2)
  let v : Nat → Bool := fun i => if i = 0 then seen else saved
  cases h : saved with
  | false => exact False.elim (safe v ⟨on, link, h⟩)
  | true => rfl

/-- Dropping the conflicting clause from the hints leaves the proof unfinished. -/
theorem incompleteSignalProof :
    LRAT.check #[.addEmpty 4 #[3, 2]] (signalCNF false) = false := by
  decide_cbv

/-- Reversing the goal polarity admits the all-true assignment. No certificate can
pass for this mutated target, even with a different list of hints. -/
theorem signalPolarityBoundary :
    CNF.Sat (fun _ => true) (signalCNF true) ∧
    ∀ w, LRAT.check w (signalCNF true) ≠ true := by
  have model := (signalEncoding (fun _ => true) true).2 ⟨rfl, Or.inr rfl, rfl⟩
  exact ⟨model, fun w h =>
    CNF.unsat_iff_not_sat.mp (LRAT.check_sound w _ h) _ model⟩

section State

variable {σ α β : Type}

/-- Ordinary predicates over one state and the returned value. -/
def stateTriple (x : StateM σ α) (P : σ → Prop) (R : α → σ → Prop) : Prop :=
  Triple (ps := .arg σ .pure) x (fun s => ULift.up (P s))
    (fun a s => ULift.up (R a s), PUnit.unit)

/-- The contract refers to the actual result and final state of the Lean program. -/
theorem stateTripleRun (x : StateM σ α) (P : σ → Prop) (R : α → σ → Prop) :
    stateTriple x P R ↔ ∀ s, P s → R (x.run s).1 (x.run s).2 := by
  rfl

theorem stateBind (x : StateM σ α) (next : α → StateM σ β)
    {P : σ → Prop} {Q : α → σ → Prop} {R : β → σ → Prop}
    (first : stateTriple x P Q) (second : ∀ a, stateTriple (next a) (Q a) R) :
    stateTriple (x >>= next) P R :=
  Std.Do.Triple.bind (m := StateM σ) (ps := .arg σ .pure)
    (P := fun s => ULift.up (P s)) (Q := fun a s => ULift.up (Q a s))
    (R := (fun b s => ULift.up (R b s), PUnit.unit)) x next first second

/-- The intermediate relation is carried on the state actually returned by stage one.
Only the Boolean observations are projected into the certificate. -/
theorem propagateSignal (x : StateM σ α) (next : α → StateM σ β)
    (P : σ → Prop) (mid : α → σ → Prop) (seen : α → Bool) (saved : β → σ → Bool)
    (first : stateTriple x P (fun a s => mid a s ∧ seen a = true))
    (second : ∀ a, stateTriple (next a) (mid a)
      (fun b s => seen a = false ∨ saved b s = true)) :
    stateTriple (x >>= next) P (fun b s => saved b s = true) := by
  apply stateBind x next first
  intro a
  apply (stateTripleRun _ _ _).2
  intro s hs
  exact signalPreserved _ _ hs.2 ((stateTripleRun _ _ _).1 (second a) s hs.1)

end State

def takeSignal : StateM Bool Bool := fun s => (s, false)

def storeSignal (a : Bool) : StateM Bool Bool := fun s => (a, a && !s)

/-- The read clears the previous bit, so the write can set it and return it. -/
theorem relaySignal :
    stateTriple (takeSignal >>= storeSignal) (fun s => s = true)
      (fun returned stored => (returned && stored) = true) := by
  apply propagateSignal takeSignal storeSignal (fun s => s = true)
    (fun _ s => s = false) id (fun returned stored => returned && stored)
  · exact (stateTripleRun _ _ _).2 (fun _ h => ⟨rfl, h⟩)
  · intro a
    apply (stateTripleRun _ _ _).2
    intro s hs
    change s = false at hs
    subst s
    cases a
    · exact Or.inl rfl
    · exact Or.inr rfl

/-- A read that fails to clear the bit returns the expected value but loses the write. -/
theorem skippedClearFails :
    ¬ stateTriple ((fun s => (s, s) : StateM Bool Bool) >>= storeSignal) (fun s => s = true)
      (fun returned stored => (returned && stored) = true) := by
  intro h
  exact Bool.false_ne_true ((stateTripleRun _ _ _).1 h true rfl)

end NyeStack.Intake
```
