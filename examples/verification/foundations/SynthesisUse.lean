import Capability
import Synthesis

/-! A1 accepts an actual search. The receiver recovers the deployed words and their proof. -/
namespace NyeStack.SynthesisUse
set_option genInjectivity false
open NyeStack.Synthesis NyeStack.Extraction

abbrev Task := Line × List Line

def make : Spec where
  Input := Task
  pre _ := True
  Out _ := Line
  post t p := p ∈ t.2 ∧ Good term (value t.1) p

def deliver : Spec where
  Input := Task
  pre _ := True
  Out _ := List Nat
  post t ws := (∃ p ∈ t.2, ws = compile (term p)) ∧
    ∀ x, execute x ws = some (value t.1 x)

def answer (req : make.Request) :
    (c : Option Line) → (∀ p, c = some p → make.post req.val p) → Option (make.Answer req)
  | none, _ => none
  | some p, h => some ⟨p,h p rfl⟩

def propose : make.Search := fun req =>
  let r := solve req.val.1 req.val.2
  answer req r.choice (fun _ h => chosen term _ r.history h)

def bridge : Spec.Reduction make deliver where
  ask r := ⟨r.val,r.property⟩
  recover _ a :=
    ⟨compile (term a.val),⟨a.val,a.property.1,rfl⟩,
     fun x => (executeCompiled x _).trans (congrArg some (a.property.2 x))⟩

def synthesize := bridge.attempt propose

theorem deploy (t : deliver.Request) (a : deliver.Answer t)
    (x : Nat) : execute x a.val = some (value t.val.1 x) := a.property.2 x

theorem empty (t : deliver.Request) (c : Option Line)
    (valid : ∀ p, c = some p → make.post t.val p) :
    (answer (bridge.ask t) c valid).map (bridge.recover t) = none ↔ c = none := by
  cases c with
  | none => exact ⟨fun _ => rfl,fun _ => rfl⟩
  | some => exact ⟨(fun e => nomatch e),(fun e => nomatch e)⟩

theorem absence (t : deliver.Request) :
    synthesize t = none ↔ ∀ c ∈ t.val.2, ¬ Good term (value t.val.1) c := by
  let r := solve t.val.1 t.val.2
  exact (empty t r.choice (fun _ h => chosen term _ r.history h)).trans
    (complete term (value t.val.1) _ r)

theorem endToEnd :
    (synthesize ⟨((2,1),[(3,0),(1,1),(2,1)]),True.intro⟩).map Subtype.val =
      some [7,0,2,6,1] ∧
    synthesize ⟨((2,1),[(3,0),(1,1)]),True.intro⟩ = none :=
  ⟨rfl,rfl⟩

end NyeStack.SynthesisUse
