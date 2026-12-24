import Telescope

/-! A use can discharge several ports with the same witness. Two individually
inhabited obligations cannot be joined at incompatible parameters. -/
namespace NyeStack.SharedWitness
open Telescope
set_option genInjectivity false

inductive Key where
  | choose
  | source (x : Bool)
  | client (x : Bool)
  | result (x : Bool)

def Reply (wanted : Bool) : Key → Type
  | .choose => Bool
  | .source x => PLift (x = false)
  | .client x => PLift (x = wanted)
  | .result x => PLift (x = false ∧ x = wanted)

def input (b : Bool) : Ports (Reply b) :=
  .ask .choose fun x =>
  .ask (.source x) fun _ =>
  .ask (.client x) fun _ =>
  .ask (.source x) fun _ => .done

def join (b : Bool) : Law (input b) where
  target a := .result a.1
  apply a := ⟨a.2.1.down,a.2.2.1.down⟩

def unresolved (b : Bool) : Ports (Reply b) :=
  .ask (.source false) fun _ => .ask (.client false) fun _ => .done

def share (b : Bool) : Plan (input b) (unresolved b) :=
  ⟨fun args => ⟨false,args.1,args.2.1,args.1,()⟩⟩

def pending (b : Bool) : Ports (Reply b) :=
  .ask (.client false) fun _ => .done

def source (b : Bool) : Plan (unresolved b) (pending b) :=
  ⟨fun later => ⟨⟨rfl⟩,later⟩⟩

def complete : Plan (pending false) .done :=
  ⟨fun _ => ⟨⟨rfl⟩,()⟩⟩

def method (b : Bool) := specialize (specialize (join b) (share b)) (source b)

theorem originalOrder (b : Bool) (xs : Args (pending b)) :
    questions (input b) ((compose (share b) (source b)).values xs) =
    [.choose,.source false,.client false,.source false] := rfl

theorem supplied (c : Cut (Reply false)) :
    let used := (compose (compose (share false) (source false)) complete).values ()
    pins c (input false) used =
      [(c.seen .choose false).row.version,
       (c.seen (.source false) ⟨rfl⟩).row.version,
       (c.seen (.client false) ⟨rfl⟩).row.version,
       (c.seen (.source false) ⟨rfl⟩).row.version] := rfl

theorem givenClient : false = false ∧ false = false :=
  (finish (specialize (method false) complete)).down

theorem staged :
    invoke (specialize (method false) complete) =
      (reduce (join false) (compose (compose (share false) (source false)) complete)).run
        (invoke (join false)) := rfl

theorem individually :
    (∃ x : Bool, x = false) ∧ (∃ y : Bool, y = true) :=
  ⟨⟨false,rfl⟩,⟨true,rfl⟩⟩

theorem incompatible (args : Args (input true)) : False := by
  have h : args.1 = false ∧ args.1 = true := ((join true).apply args).down
  exact nomatch h.1.symm.trans h.2

theorem remainsOpen (args : Args (pending true)) : False :=
  incompatible ((compose (share true) (source true)).values args)

theorem noSilentCompletion (p : Plan (input true) .done) : False := incompatible (p.values ())

end NyeStack.SharedWitness
