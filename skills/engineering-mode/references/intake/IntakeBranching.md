# IntakeBranching

```lean
import IntakeTraces
import IntakeObservation
import Cslib.Foundations.Semantics.LTS.Bisimulation

namespace NyeStack.Intake
open CategoryTheory Cslib Cslib.LTS

universe u v l

/-- Pointed transition systems ordered by the existence of a simulation. -/
structure PointedProcess (L : Type l) where
  State : Type u
  system : LTS State L
  start : State

namespace PointedProcess

variable {L : Type l}

instance : Preorder (PointedProcess.{u} L) where
  le p q := Similarity p.system q.system p.start q.start
  le_refl p := HomSimilarity.refl p.start
  le_trans _ _ _ := Similarity.trans

def words (L : Type l) : PointedProcess.{u} L ⥤ Set (List L) :=
  orderedValue (fun p => p.system.traces p.start) (by
    intro p q h
    obtain ⟨_, hr, hs⟩ := leOfHom h
    exact hs.traces_subset hr)

theorem equalWords (p q : PointedProcess.{u} L) (a : p ≤ q) (b : q ≤ p) :
    p.system.traces p.start = q.system.traces q.start :=
  mutualValue (words L) (homOfLE a) (homOfLE b)

end PointedProcess

namespace EventCover

variable {X : Type u} {Y : Type v} {L : Type l}
variable {f : X → Y} {edge : X → L → X → Prop} {out : Y → L → Y → Prop}

/-- The two simulations use the same graph, a stronger condition than mutual simulation. -/
theorem branching (h : EventCover f edge out) :
    IsBisimulation (machine edge) (machine out) (fun x y => f x = y) :=
  IsBisimulation.isSimulation_iff.mpr ⟨h.forward, h.backward⟩

theorem wordsViaBranching (h : EventCover f edge out) (x : X) :
    (machine edge).traces x = (machine out).traces (f x) :=
  h.branching.traceEq rfl

theorem deterministic (s : LTS X L) (t : LTS Y L)
    [s.Deterministic] [t.Deterministic] (x : X) (y : Y)
    (h : s.traces x = t.traces y) : Bisimilarity s t x y :=
  Bisimilarity.deterministic_traceEq_bisim h

theorem nondeterministic :
    ∃ (S A : Type) (s : LTS S A), HomBisimilarity s ≠ HomTraceEq s :=
  Bisimilarity.bisimilarity_neq_traceEq

/-- The two continuations must be available at one and the same derivative. -/
def choice (e : X → L → X → Prop) (x : X) (a b c : L) : Prop :=
  ∃ z p q, e x a z ∧ e z b p ∧ e z c q

theorem reflectsChoice (h : EventCover f edge out) (x : X) (a b c : L) :
    choice edge x a b c ↔ choice out (f x) a b c := by
  have bis := h.branching
  constructor
  · rintro ⟨z, p, q, ha, hb, hc⟩
    obtain ⟨t, ht, hz⟩ := bis.follow_fst (show f x = f x from rfl) ha
    obtain ⟨u, hu, _⟩ := bis.follow_fst hz hb
    obtain ⟨v, hv, _⟩ := bis.follow_fst hz hc
    exact ⟨t, u, v, ht, hu, hv⟩
  · rintro ⟨z, p, q, ha, hb, hc⟩
    obtain ⟨t, ht, hz⟩ := bis.follow_snd (show f x = f x from rfl) ha
    obtain ⟨u, hu, _⟩ := bis.follow_snd hz hb
    obtain ⟨v, hv, _⟩ := bis.follow_snd hz hc
    exact ⟨t, u, v, ht, hu, hv⟩

/-- A hidden flag can change on every step without changing the next enabled actions. -/
def flagged (e : X → L → X → Prop) (x : X × Bool) (a : L) (z : X × Bool) : Prop :=
  e x.1 a z.1 ∧ z.2 = !x.2

theorem flagCover (e : X → L → X → Prop) : EventCover Prod.fst (flagged e) e :=
  ⟨fun _ _ _ ha => ha.1, fun x _ z ha => ⟨(z, !x.2), ⟨ha, rfl⟩, rfl⟩⟩

theorem flagChoice :
    choice (flagged (fun x a y : Bool => y = (x != a))) (false, true) true false true :=
  ((flagCover _).reflectsChoice _ _ _ _).mpr ⟨true, true, false, rfl, rfl, rfl⟩

end EventCover
end NyeStack.Intake
```
