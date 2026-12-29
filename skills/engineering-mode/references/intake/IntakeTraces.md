# IntakeTraces

```lean
import IntakeSymmetry
import TraceCompilation
import Cslib.Foundations.Semantics.LTS.TraceEq
import Mathlib.GroupTheory.GroupAction.Defs

/-!
The same cover checks projected reachability and finite labeled traces.
The latter include the empty word and all prefixes. No fairness assumption
or assertion about elapsed time or branch multiplicity is used.
-/
namespace NyeStack.Intake

universe u v w l

namespace EventCover

variable {X : Type u} {Y : Type v} {L : Type l}
variable {f : X → Y} {edge : X → L → X → Prop} {out : Y → L → Y → Prop}

def machine (e : X → L → X → Prop) : Cslib.LTS X L := ⟨e⟩

theorem forward (h : EventCover f edge out) :
    Cslib.LTS.IsSimulation (machine edge) (machine out) (fun x y => f x = y) := by
  intro x y eq a z hx
  subst y
  exact ⟨f z,h.push x a z hx,rfl⟩

theorem backward (h : EventCover f edge out) :
    Cslib.LTS.IsSimulation (machine out) (machine edge) (fun y x => f x = y) := by
  intro y x eq a t hy
  subst y
  exact h.lift x a t hy

/-- Each inclusion uses a different direction of the step law. -/
theorem traces (h : EventCover f edge out) (x : X) :
    (machine edge).traces x = (machine out).traces (f x) := by
  apply Set.Subset.antisymm
  · exact h.forward.traces_subset rfl
  · exact h.backward.traces_subset rfl

/-- A quotient can match the reachable image while adding words. -/
theorem spuriousWord :
    [(),()] ∈ (machine (imageEdge InvariantTransfer.erase oneShot)).traces () ∧
    [(),()] ∉ (machine oneShot).traces false := by
  have step : imageEdge InvariantTransfer.erase oneShot () () () :=
    ⟨false,true,rfl,⟨rfl,rfl⟩,rfl⟩
  constructor
  · exact ⟨(),.stepL step (.stepL step .refl)⟩
  · intro h
    obtain ⟨s,hs,rest⟩ := (Cslib.LTS.mem_traces_cons_iff () [()]).mp h
    obtain ⟨_,ht⟩ := (Cslib.LTS.mem_traces_singleton_iff ()).mp rest
    exact Bool.false_ne_true (ht.1.symm.trans hs.2)

end EventCover

namespace OrbitReduction

open EventCover
variable {X : Type u} {L : Type l}
variable (G : Type w) [Group G] [MulAction G X]

def projectState (x : X) : MulAction.orbitRel.Quotient G X :=
  Quotient.mk (MulAction.orbitRel G X) x

/-- Every state in a fiber is obtained by a legal relabeling. -/
theorem orbitCover (edge : X → L → X → Prop)
    (equivariant : ∀ (g : G) x a z, edge x a z → edge (g • x) a (g • z)) :
    EventCover (projectState G) edge (imageEdge (projectState G) edge) := by
  refine ofSymmetries (fun (g : G) (x : X) => g • x) ?_ ?_ equivariant
  · intro g x
    exact MulAction.orbitRel.Quotient.quotient_smul_eq (g := g) (a := x)
  · intro x z eq
    have related := Quotient.exact (s := MulAction.orbitRel G X) (a := z) (b := x) eq.symm
    exact related

theorem orbitTraces (edge : X → L → X → Prop)
    (equivariant : ∀ (g : G) x a z, edge x a z → edge (g • x) a (g • z)) (x : X) :
    (machine edge).traces x =
      (machine (imageEdge (projectState G) edge)).traces (projectState G x) :=
  (orbitCover G edge equivariant).traces x

open InvariantTransfer

/-- The initial set can distinguish names. Only the observation must be
invariant if a statement about the quotient is to recover this safety claim. -/
theorem orbitSafety {S : Type} [MulAction G S] (edge : S → L → S → Prop)
    (equivariant : ∀ (g : G) x a z, edge x a z → edge (g • x) a (g • z))
    (p ok : S → Prop) (invariant : ∀ (g : G) x, ok (g • x) ↔ ok x) :
    (∀ x, reachable (system edge p) x → ok x) ↔
      ∀ y, reachable (system (imageEdge (projectState G) edge) (image (projectState G) p)) y →
        image (projectState G) ok y := by
  refine (orbitCover G edge equivariant).safety p ok (image (projectState G) ok) ?_
  intro x
  constructor
  · exact fun hx => ⟨x,hx,rfl⟩
  · rintro ⟨z,hz,eq⟩
    have related := Quotient.exact (s := MulAction.orbitRel G S) (a := z) (b := x) eq
    obtain ⟨g,hg⟩ := (show ∃ g : G, g • x = z from related)
    exact (invariant g x).mp (hg.symm ▸ hz)

end OrbitReduction

namespace Commit

open EventCover
variable {I V : Type}

/-- Fault-free atomic write-once register. A successful decision either
commits the proposal or reads back the value already committed. -/
def decision (old : Option V) (proposal : V) (next : Option V) : Prop :=
  (old = none ∨ old = some proposal) ∧ next = some proposal

/-- Any replica may issue the next successful decision. Its identity stays
in the state but is hidden from the value trace. -/
def replica (old : I × Option V) (proposal : V) (next : I × Option V) : Prop :=
  decision old.2 proposal next.2

theorem forgetIssuer :
    EventCover Prod.snd (replica (I := I) (V := V)) decision where
  push _ _ _ h := h
  lift x _ y h := ⟨(x.1,y),h,rfl⟩

theorem committed (v : V) (rest : List V)
    (h : rest ∈ (machine decision).traces (some v)) :
    ∀ w, w ∈ rest → w = v := by
  induction rest with
  | nil => exact fun _ hw => False.elim (List.not_mem_nil hw)
  | cons a tail ih =>
    obtain ⟨s,step,hs⟩ := (Cslib.LTS.mem_traces_cons_iff a tail).mp h
    have ha : a = v := by
      rcases step.1 with impossible | eq
      · cases impossible
      · exact (Option.some.inj eq).symm
    have fixed : s = some v := step.2.trans (congrArg some ha)
    rw [fixed] at hs
    intro w hw
    exact (List.mem_cons.mp hw).elim (fun e => e.trans ha) (ih hs w)

/-- From any initial issuer, the whole finite decision history agrees. -/
theorem agreement (i : I) (v : V) (rest : List V)
    (h : v :: rest ∈ (machine replica).traces (i,none)) :
    ∀ w, w ∈ rest → w = v := by
  rw [forgetIssuer.traces] at h
  obtain ⟨s,step,hs⟩ := (Cslib.LTS.mem_traces_cons_iff v rest).mp h
  have fixed : s = some v := step.2
  rw [fixed] at hs
  exact committed v rest hs

theorem twoIssuers (i j : I) (v : V) :
    (machine replica).MTr (i,none) [v,v] (j,some v) :=
  .stepL (s2 := (i,some v)) ⟨.inl rfl,rfl⟩ (.stepL ⟨.inr rfl,rfl⟩ .refl)

theorem conflicting : [false,true] ∉ (machine replica).traces (false,none) := by
  intro h
  exact Bool.false_ne_true (agreement false false [true] h true (.head [])).symm

end Commit

namespace Invocations

open EventCover Semantics Extraction TraceCompilation

/-- Each call has its own input, returned value and ordered log of events. -/
abbrev Call := Nat × Nat × Log

def source (t : Term) (a : Call) (s : Term) :=
  s = t ∧ Derives a.1 t a.2.1 ∧ a.2.2 = observe t []

def target (words : List Nat) (a : Call) (next : List Nat) :=
  next = words ∧ behavior a.1 words = some a.2

theorem compileCover : EventCover compile source target where
  push t a s h :=
    ⟨congrArg compile h.1,(iffTrace a.1 t a.2.1 a.2.2).mpr h.2⟩
  lift t a words h :=
    ⟨t,⟨rfl,(iffTrace a.1 t a.2.1 a.2.2).mp h.2⟩,h.1.symm⟩

/-- All finite sequences of successful calls, including varying inputs. -/
theorem histories (t : Term) :
    (machine source).traces t = (machine target).traces (compile t) :=
  compileCover.traces t

theorem resultInsufficient :
    execute 3 [0,7,1] = execute 3 [7,0,1] ∧
    (machine target).traces [0,7,1] ≠ (machine target).traces [7,0,1] := by
  refine ⟨wrongOrder.1,?_⟩
  intro same
  let call : Call := (3,5,[.get,.constant 2])
  have first : [call] ∈ (machine target).traces [0,7,1] :=
    ⟨[0,7,1],.stepL ⟨rfl,rfl⟩ .refl⟩
  rw [same] at first
  obtain ⟨_,h⟩ := (Cslib.LTS.mem_traces_singleton_iff call).mp first
  have ref : behavior 3 [0,7,1] = some call.2 := rfl
  exact wrongOrder.2 (ref.trans h.2.symm)

end Invocations
end NyeStack.Intake
```
