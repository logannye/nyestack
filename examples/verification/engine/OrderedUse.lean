import Ranked
import Telescope

/-! Two implementations of a delayed Boolean signal. Current output suffices
for a single question but loses information needed to answer the next one. -/
namespace NyeStack.OrderedUse
open Ranked Telescope
set_option genInjectivity false

inductive Op where
  | idle | pulse | tick | weave

def symbols : Signature := ⟨Op,fun f =>
  match f with
  | .idle | .pulse => 0
  | .tick => 1
  | .weave => 2⟩

abbrev Input := Tree symbols
abbrev Source := Bool × Bool
structure Buffer where
  pending : Bool
  current : Bool

def left : Algebra symbols Source
  | .idle, _ => (false,false)
  | .pulse, _ => (false,true)
  | .tick, x => ((x ⟨0,by decide⟩).2,(x ⟨0,by decide⟩).1)
  | .weave, x => ((x ⟨0,by decide⟩).2,(x ⟨1,by decide⟩).1)

def right : Algebra symbols Buffer
  | .idle, _ => ⟨false,false⟩
  | .pulse, _ => ⟨true,false⟩
  | .tick, x => ⟨(x ⟨0,by decide⟩).current,(x ⟨0,by decide⟩).pending⟩
  | .weave, x => ⟨(x ⟨1,by decide⟩).current,(x ⟨0,by decide⟩).pending⟩

def quiet : Input := .node .idle Fin.elim0
def pulse : Input := .node .pulse Fin.elim0
def later (t : Input) : Input := .node .tick (fun _ => t)
def weave (t u : Input) : Input :=
  .node .weave (fun i => if i.val = 0 then t else u)

def view (t : Input) := (fold left t).1
def nextView (t : Input) := view (later t)

theorem insufficient : ¬ Factors view nextView :=
  collision quiet pulse rfl (fun h => nomatch h)

theorem repair : Factors (fold left) nextView := ⟨Prod.snd,fun _ => rfl⟩

def same (x : Source) (y : Buffer) := x.1 = y.current
def extra (x : Source) (y : Buffer) := x.2 = y.pending
def relation (x : Source) (y : Buffer) := same x y ∧ extra x y

theorem insufficientStep : ¬ Closed left right same :=
  by
    intro closed
    have bad : false = true :=
      closed .tick (fun _ => fold left quiet) (fun _ => fold right pulse)
        (fun _ => (show same (fold left quiet) (fold right pulse) from rfl))
    cases bad

theorem strengthen : Closed left right relation := by
  intro f
  cases f <;> intro xs ys ih
  · exact ⟨rfl,rfl⟩
  · exact ⟨rfl,rfl⟩
  · exact ⟨(ih ⟨0,by decide⟩).2,(ih ⟨0,by decide⟩).1⟩
  · exact ⟨(ih ⟨0,by decide⟩).2,(ih ⟨1,by decide⟩).1⟩

inductive Goal where
  | stable | observe | all

def Evidence : Goal → Type
  | .stable => PLift (Closed left right relation)
  | .observe => PLift (∀ x y, relation x y → x.1 = y.current)
  | .all => PLift (Agrees left right Prod.fst Buffer.current)

def required : Ports Evidence := .ask .stable fun _ => .ask .observe fun _ => .done
def remaining : Ports Evidence := .ask .observe fun _ => .done

def general : Law required where
  target _ := .all
  apply a := ⟨transport left right relation Prod.fst Buffer.current a.1.down a.2.1.down⟩

def first : Plan required remaining := ⟨fun xs => ⟨⟨strengthen⟩,xs⟩⟩
def second : Plan remaining .done := ⟨fun _ => ⟨⟨fun _ _ h => h.1⟩,()⟩⟩

theorem method : Agrees left right Prod.fst Buffer.current :=
  (finish (specialize (specialize general first) second)).down

theorem consumer (t : Input) : (fold right t).current = view t := (method t).symm

theorem returnEarlier (t : Input) : (fold right t).pending = nextView t :=
  consumer (later t)

theorem changedReadout : ¬ Agrees left right Prod.fst Buffer.pending :=
  refute pulse (fun h => nomatch h)

theorem orderMatters : view (weave pulse quiet) ≠ view (weave quiet pulse) :=
  fun h => nomatch h

theorem keepRepeated : view (weave pulse pulse) ≠ view pulse := fun h => nomatch h

end NyeStack.OrderedUse
