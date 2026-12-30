# IntakeReduction

```lean
import Mathlib.Order.GaloisConnection.Basic
import Mathlib.Topology.MetricSpace.Lipschitz

namespace NyeStack.Intake

universe u v w

/-- Only answers satisfying the receiving specification count. -/
structure Requirement where
  Context : Type u
  Answer : Context → Type v
  Accept : (x : Context) → Answer x → Prop

namespace Requirement

variable {R : Requirement.{u,v}} {S : Requirement} {T : Requirement} {U : Requirement}

def solved (R : Requirement) (x : R.Context) := ∃ a, R.Accept x a

/-- Pull a context back to the supplier. Decode each accepted answer in the original context. -/
structure Reduction (R S : Requirement) where
  ask : R.Context → S.Context
  decode : ∀ x, S.Answer (ask x) → R.Answer x
  sound : ∀ x a, S.Accept (ask x) a → R.Accept x (decode x a)

def identity (R : Requirement) : Reduction R R :=
  ⟨id, fun _ => id, fun _ _ h => h⟩

def Reduction.thenUse (f : Reduction R S) (g : Reduction S T) : Reduction R T where
  ask x := g.ask (f.ask x)
  decode x a := f.decode x (g.decode (f.ask x) a)
  sound x a h := f.sound x _ (g.sound _ a h)

theorem associative (a : Reduction R S) (b : Reduction S T) (c : Reduction T U) :
    (a.thenUse b).thenUse c = a.thenUse (b.thenUse c) := rfl

theorem units (f : Reduction R S) :
    (identity R).thenUse f = f ∧ f.thenUse (identity S) = f := ⟨rfl, rfl⟩

theorem transport (f : Reduction R S) (x : R.Context) (h : S.solved (f.ask x)) : R.solved x := by
  obtain ⟨a, ha⟩ := h
  exact ⟨f.decode x a, f.sound x a ha⟩

theorem rejectSupplier (f : Reduction R S) (x : R.Context) (h : ¬ R.solved x) :
    ¬ S.solved (f.ask x) := fun hs => h (transport f x hs)

theorem insufficient (R : Requirement.{u,v}) (x : R.Context) (h : R.solved x) :
    ∃ S : Requirement.{u,v}, ∃ f : Reduction R S, ¬ S.solved (f.ask x) ∧ R.solved x :=
  ⟨⟨R.Context, R.Answer, fun _ _ => False⟩,
    ⟨id, fun _ => id, fun _ _ hf => hf.elim⟩, fun ⟨_, hf⟩ => hf, h⟩

/-- One solution must satisfy both uses, whereas proof alternatives need not share it. -/
theorem noCommonWitness :
    (∃ a : Bool, a = true) ∧ (∃ a : Bool, a = false) ∧ ¬ ∃ a : Bool, a = true ∧ a = false :=
  ⟨⟨true, rfl⟩, ⟨false, rfl⟩, fun ⟨_, ht, hf⟩ => Bool.noConfusion (ht.symm.trans hf)⟩

end Requirement

/-- Predicate transport is an adjunction even for a many-to-one observation. -/
theorem predicateTransport {X : Type u} {Y : Type v} (f : X → Y) :
    GaloisConnection (Set.image f) (Set.preimage f) :=
  fun _ _ => Set.image_subset_iff

theorem closingGap :
    (fun _ : Bool => ()) ⁻¹' ((fun _ : Bool => ()) '' {true}) ≠ ({true} : Set Bool) := by
  intro h
  have hf : false ∈ (fun _ : Bool => ()) ⁻¹' ((fun _ : Bool => ()) '' {true}) :=
    ⟨true, rfl, rfl⟩
  rw [h] at hf
  exact Bool.false_ne_true hf

/-- Serial errors in the intermediate and final metrics. The gain is required on both inputs. -/
theorem serialError {X : Type u} {Y : Type v} {Z : Type w}
    [PseudoMetricSpace Y] [PseudoMetricSpace Z] (f g : X → Y) (h k : Y → Z)
    (D : Set Y) (L : NNReal) (bound : LipschitzOnWith L h D)
    (x : X) (hf : f x ∈ D) (hg : g x ∈ D) {e d : ℝ}
    (one : dist (f x) (g x) ≤ e) (two : dist (h (g x)) (k (g x)) ≤ d) :
    dist (h (f x)) (k (g x)) ≤ L * e + d :=
  (dist_triangle _ (h (g x)) _).trans
    (add_le_add ((bound.dist_le_mul _ hf _ hg).trans (mul_le_mul_of_nonneg_left one L.coe_nonneg)) two)

end NyeStack.Intake
```
