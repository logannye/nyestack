# Epistemic Engine interoperability

Use the [replay command](README.md#replay) to check these Lean clients. Each block is a complete module, copied verbatim into a fresh directory. The provider files remain external. The command checks the provider and client digests before compilation. A source change requires a fresh compatibility review.

## Phase 0.4

For **every successfully built plan**, recover its own checker, judgment, binders, dependent pairs and substitution. Imports use the plan's context and term maps. The concrete consumer combines a function and an argument from different branches. Their original indices would collide if copied directly. The proof derives both leaves and the final application in the receiving system. A second theorem excludes any successful reply at the empty type.

### EngineClient

```lean
import Applications
import Binding
import PhaseFour

namespace NyeStack.Engine
open PhaseFour.Pairs
variable {p q : Plan} {M N : Manifest}

def kernel (ok : p.run = some M) : Kernel where
  Ctx := Ctx
  Tm := Tm
  has := M.language.has
  check := p.check
  decides := fun _ _ _ => Plan.checkedAt ok
  pi := Tm.pi
  app := Tm.app
  sub x := Tm.sub x 0
  applyLaw := fun _ _ _ _ _ a b => (Plan.checkedAt ok).mp
    (Plan.applyProof ((Plan.checkedAt ok).mpr a) ((Plan.checkedAt ok).mpr b))

def binding (ok : p.run = some M) : Kernel.Binding (kernel ok) where
  univ := Tm.univ
  extend := List.cons
  lam := Tm.lam
  intro _ _ _ _ _ _ a b t := ⟨a.1,.lam a.2 b.2 t.2⟩
  cut _ _ _ _ _ a b := (Plan.checkedAt ok).mp
    (Plan.cut ((Plan.checkedAt ok).mpr a) ((Plan.checkedAt ok).mpr b))

def pairs (ok : p.run = some M) : Kernel.Pairs (binding ok) where
  sigma := Tm.sig
  pair := Tm.pair
  fst := Tm.fst
  snd := Tm.snd
  intro _ _ _ _ _ _ _ a b x y := ⟨a.1,.pair a.2 b.2 x.2 y.2⟩
  split _ _ _ _ h := ⟨⟨h.1,.fst h.2⟩,⟨h.1,.snd h.2⟩⟩

def route (a : q.run = some N) (b : p.run = some M) (r : Plan.Route q p) :
    Kernel.Transport (kernel a) (kernel b) :=
  ⟨r.env,r.term,fun _ _ _ h => (Plan.checkedAt b).mp (r.check b ((Plan.checkedAt a).mpr h))⟩

def receive (ok : p.run = some M) (r : Plan.Route q p) {t A : Tm}
    (h : q.check [] t A = true) : (kernel ok).Declaration [] :=
  ⟨r.term [] A,r.term [] t,(Plan.checkedAt ok).mp (r.closed ok h)⟩

theorem reflected (ok : p.run = some M) (r : Plan.Route q p) {A f : Tm} {i}
    (h : q.check [] f (.pi A (VoidTy i)) = true) :
    ¬ Nonempty ((kernel ok).Solution [] (r.term [] A)) := by
  rintro ⟨⟨x,v⟩⟩
  have e := (Plan.checkedAt ok).mpr v
  exact Bool.noConfusion ((r.refutation ok h x).symm.trans e)

open Consumer
def fn : Kernel.Key := ⟨1,1,0⟩
def arg : Kernel.Key := ⟨2,1,0⟩
def program : Kernel.Recipe (kernel admitted) :=
  .call (Tm.var 2) (Tm.var 3) (.use fn) (.use arg)

def library (a : left.check [] idK idType = true)
    (b : right.check [] (.var 0) (.var 1) = true) : (kernel admitted).Catalog [] :=
  fun k => if k = fn then some (receive admitted importLeft a)
    else if k = arg then some (receive admitted importRight b) else none

theorem combined (a : left.check [] idK idType = true)
    (b : right.check [] (.var 0) (.var 1) = true) :
    program.replay (library a b) (Tm.var 2) = some useRight := by
  apply Kernel.Recipe.complete
  let l := receive admitted importLeft a
  let r := receive admitted importRight b
  have f : Kernel.Recipe.Derives (library a b) (.use fn) (Tm.pi (.var 2) (.var 3)) l.term := by
    exact .use (d := l) rfl l.valid
  have x : Kernel.Recipe.Derives (library a b) (.use arg) (Tm.var 2) r.term :=
    .use (d := r) rfl r.valid
  have result := (kernel admitted).applyLaw _ _ _ _ _ f.valid x.valid
  exact .call f x result result

theorem imported :
    ∃ (a : left.check [] idK idType = true) (b : right.check [] (.var 0) (.var 1) = true),
      program.replay (library a b) (Tm.var 2) = some useRight := by
  obtain ⟨_,g,_⟩ := nativeOK.sound.formed 0
  have x : native.language.has [] (.var 0) (.var 1) := ⟨g,.var (A := .var 0) rfl⟩
  have f : native.language.has [] idK idType := by
    refine ⟨g,.lam (i := 0) (j := 0) ?_ ?_ ?_⟩
    · exact .var (A := .univ 0) rfl
    · exact .var (A := .univ 0) rfl
    · exact .var (A := .var 1) rfl
  exact ⟨(Plan.checkedAt (Plan.execute leftBuild)).mpr f,
    (Plan.checkedAt (Plan.execute rightBuild)).mpr x,combined _ _⟩

theorem projections :
    (pairs admitted).snd pack = read ∧ (kernel admitted).has [] read (Tm.var 2) :=
  ⟨rfl,(Plan.checkedAt admitted).mp eliminates⟩

#print axioms imported

theorem wrongGoal (a : left.check [] idK idType = true)
    (b : right.check [] (.var 0) (.var 1) = true) (t : Tm) :
    program.replay (library a b) (VoidTy 0) ≠ some t := by
  intro h
  have e := (Plan.checkedAt admitted).mpr (Kernel.Recipe.sound h).valid
  rw [Plan.noVoid] at e
  cases e

#print axioms combined
#print axioms wrongGoal
#print axioms reflected
end NyeStack.Engine
```

## Transfer snapshot

Every rule library gives a theory. Interpret open trees with evidence for every hole. In the other direction a valid translation yields a rule whose output is a checked tree at the destination. Composition preserves the judgment and agrees structurally with consecutive translations.

### TransferClient

```lean
import Applications
import Compose

namespace NyeStack.Transfer
open PhaseFive
universe u v w x y z a b c i j

/-- Export the exact port family and judgment indices of a library of rules. -/
def theory {J : Type u} {E : J → Type v} {R : Type i}
    (lib : R → Rule.{u,v,w} J E) : Theory where
  J := J
  Rule := R
  Port r := (lib r).Slot
  need r := (lib r).need
  gives r := (lib r).gives

theorem atHole {A : Theory} {I : Type j} {Γ : I → A.J} {i : I} {q}
    (d : Checks A Γ (.hole i) q) : Γ i = q := by cases d; rfl

theorem atNode {A : Theory} {I : Type j} {Γ : I → A.J} {r : A.Rule} {f q}
    (d : Checks A Γ (.node r f) q) :
    A.gives r = q ∧ ∀ i, Checks A Γ (f i) (A.need r i) := by
  cases d with
  | node _ h => exact ⟨rfl,h⟩

/-- Interpret a checked tree without choice. The tree is data, its validity is a proof.
    Every hole requires evidence at the original judgment. -/
def interpret {J : Type u} {E : J → Type v} {R : Type i}
    (lib : R → Rule.{u,v,w} J E) {I : Type j} {Γ : I → J}
    (inputs : ∀ i, E (Γ i)) (t : Tree (theory lib) I) :
    ∀ q, Checks (theory lib) Γ t q → E q :=
  match t with
  | .hole i => fun _ d => (atHole d) ▸ inputs i
  | .node r f => fun _ d =>
    (atNode d).1 ▸ (lib r).assemble (fun i => interpret lib inputs (f i) _ ((atNode d).2 i))

variable {A : Theory.{u,v,w}} {B : Theory.{x,y,z}} {C : Theory.{a,b,c}} {I : Type i}

abbrev Proof (Δ : I → B.J) (q : B.J) := {t : Tree B I // Checks B Δ t q}

/-- Import a checked translation template as a reusable rule at the destination. -/
def receive {F : Scheme A B} (h : F.Valid) (Δ : I → B.J) (r : A.Rule) :
    Rule B.J (Proof (B := B) Δ) where
  Slot := A.Port r
  need i := F.on (A.need r i)
  gives := F.on (A.gives r)
  assemble p := ⟨_,(h r).cut (fun i => (p i).property)⟩

def via {F : Scheme A B} {G : Scheme B C} (h : F.Valid) (k : G.Valid)
    (Δ : I → C.J) (r : A.Rule) : Rule C.J (Proof (B := C) Δ) :=
  receive (h.comp k) Δ r

theorem coherent {F : Scheme A B} {G : Scheme B C} (h : F.Valid) (k : G.Valid)
    {Γ : I → A.J} {q : A.J} (p : Proof (B := A) Γ q) :
    Checks C (fun i => G.on (F.on (Γ i))) ((F.comp G).send p.val) (G.on (F.on q)) ∧
      Tree.Same ((F.comp G).send p.val) (G.send (F.send p.val)) :=
  ⟨(h.comp k).send p.property, F.sequential G p.val⟩

#print axioms interpret
#print axioms via
#print axioms coherent
end NyeStack.Transfer
```

## Joint application

The merged receiver supplies a rule with one missing function. Translate its tree by the identity scheme, fill the port from the other branch and return the resulting term to the original checker. This is an interoperability test of the two pinned interfaces. It does not validate unrelated translations.

### JointClient

```lean
import EngineClient
import TransferClient

namespace NyeStack.Joint
open PhaseFour.Pairs PhaseFour.Pairs.Consumer PhaseFive Engine Transfer

/-- An open rule at the merged receiver. The function is still owed. -/
def lib (b : right.check [] (.var 0) (.var 1) = true) (_ : Unit) :
    Rule Tm ((kernel admitted).Solution []) :=
  Kernel.specialize (K := kernel admitted) (g := []) (A := Tm.var 2) (Tm.var 3)
    ⟨Tm.var 1,(Engine.receive admitted importRight b).valid⟩

def result (a : left.check [] idK idType = true) (b : right.check [] (.var 0) (.var 1) = true) :
    (kernel admitted).Solution [] (Tm.var 2) :=
  let F := Scheme.unit (theory (lib b))
  let proof := (Scheme.validUnit _).send (Tree.primitive (A := theory (lib b)) ())
  interpret (lib b) (Γ := (lib b ()).need)
    (fun _ => ⟨_,(Engine.receive admitted importLeft a).valid⟩)
    (F.send (Tree.generator (theory (lib b)) ())) (Tm.var 2) proof

theorem roundTrip (a : left.check [] idK idType = true)
    (b : right.check [] (.var 0) (.var 1) = true) :
    (result a b).val = useRight ∧ client.check [] (result a b).val (.var 2) = true :=
  ⟨rfl,(Plan.checkedAt admitted).mpr (result a b).property⟩

#print axioms roundTrip
end NyeStack.Joint
```
