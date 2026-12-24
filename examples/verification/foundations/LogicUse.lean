import Extension
import Sufficiency
import SharedWitness

/-! A receiver can use the same proved transformation inside all term
    contexts, under all input assignments, and through machine execution. -/
namespace NyeStack.LogicUse
set_option genInjectivity false
open Interpretation Semantics Extension Extraction

def termPair (a : Synthesis.Line × Synthesis.Line) := (Synthesis.term a.1,Synthesis.term a.2)

theorem embedded (h p : Synthesis.Line × Synthesis.Line) :
    Entails programs (i := ()) (termPair h) (termPair p) ↔ Entails linear (i := ()) h p :=
  conservative arithmetic (i := ()) h p

theorem oldValid (p : Synthesis.Line × Synthesis.Line) :
    Valid programs (i := ()) (Synthesis.term p.1,Synthesis.term p.2) ↔
    Valid linear (i := ()) p :=
  reflect arithmetic.toMap (covered arithmetic) (i := ()) p

theorem contextualCode (s t : Term) :
    Equal s t ↔ ∀ c x y,
      execute x (compile (plug s c)) = some y ↔ execute x (compile (plug t c)) = some y := by
  constructor
  · intro same c x y
    exact (corresponds _ _ _).trans
      (((contextual s t).mp same c x y).trans (corresponds _ _ _).symm)
  · intro h
    exact (contextual s t).mpr (fun c x y => (corresponds _ _ _).symm.trans
      ((h c x y).trans (corresponds _ _ _)))

theorem executable (p : Synthesis.Line) (cs : List Synthesis.Line) (c : Synthesis.Line)
    (h : (Synthesis.solve p cs).choice = some c) (x : Nat) :
    Derives x (Synthesis.term c) (Synthesis.value p x) :=
  (corresponds _ _ _).mp (Synthesis.delivered _ _ _ (Synthesis.solve p cs) h x)

open Sufficiency

theorem inMemory :
    Nonempty (∀ i, Observation.Decoder (Observation.exactTask
      (fun _ => True) visible (question i))) :=
  (factor _ _ _ replay false).mp twoBits.1

open Telescope

theorem ordered (b : Bool) :
    ((reduce (SharedWitness.join b) (SharedWitness.share b)).thenDo
      (reduce (specialize (SharedWitness.join b) (SharedWitness.share b))
        (SharedWitness.source b))).run (invoke (SharedWitness.join b)) =
    invoke (SharedWitness.method b) :=
  throughA1 (SharedWitness.join b) (SharedWitness.share b) (SharedWitness.source b)

end NyeStack.LogicUse
