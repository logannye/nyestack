import Sufficiency

/-! A caller asks about readings produced by designated states. A rival
state may produce one of those readings without being a designated state.
A decoder must be correct on the whole corresponding fiber. -/
namespace NyeStack.ObservableRange
set_option genInjectivity false
open Sufficiency Observation

variable {X M U : Type} (active : X → Prop) (view : X → M) (want : X → U)

def onImage (x : X) := ∃ a, active a ∧ view a = view x

def anchored := ∀ a, active a → ∀ x, view x = view a → want x = want a

theorem inRange (x : X) (h : active x) : onImage active view x := ⟨x,h,rfl⟩

theorem whole :
    anchored active view want ↔ Refines (onImage active view) view want := by
  constructor
  · rintro ok x y ⟨a,ha,e⟩ _ same
    exact (ok a ha x e.symm).trans (ok a ha y (e.trans same).symm).symm
  · intro ok a h x same
    exact ok x a ⟨a,h,same.symm⟩ (inRange _ _ _ h) same

theorem decode (r : Representatives (onImage active view) view) (fallback : U) :
    anchored active view want ↔ Nonempty (Decoder (exactTask (onImage active view) view want)) :=
  (whole active view want).trans
    ⟨fun ok => ⟨recover _ _ r want fallback ok⟩,fun ⟨d⟩ => necessary _ _ _ d⟩

/-- A complete finite table can supply its own representatives. -/
def restrict (r : Representatives (fun _ => True) view) :
    Representatives (onImage active view) view where
  pick := r.pick
  image x h := by
    obtain ⟨y,found,_,e⟩ := r.image x trivial
    obtain ⟨a,ha,t⟩ := h
    exact ⟨y,found,⟨a,ha,t.trans e.symm⟩,e⟩

theorem smaller {other : X → Prop} (sub : ∀ x, other x → active x)
    (h : anchored active view want) : anchored other view want :=
  fun a m => h a (sub a m)

theorem sufficient (r : Representatives (fun _ => True) view) (fallback : U)
    (h : anchored active view want) :
    Nonempty (Decoder (exactTask (onImage active view) view want)) :=
  (decode _ _ _ (restrict active view r) fallback).mp h

def selected (x : Bool × Bool) := x = (true,true)

theorem restricted :
    Refines selected Prod.fst Prod.snd ∧ ¬anchored selected Prod.fst Prod.snd :=
  ⟨fun _ _ a b _ => congrArg Prod.snd (a.trans b.symm),
    fun h => Bool.noConfusion (h (true,true) rfl (true,false) rfl)⟩

theorem lessThanGlobal :
    anchored selected Prod.fst (fun x => x.1 || x.2) ∧
    ¬Refines (fun _ : Bool × Bool => True) Prod.fst (fun x => x.1 || x.2) := by
  constructor
  · rintro _ rfl x same
    have e : x.1 = true := same
    change (x.1 || x.2) = true
    rw [e]
    rfl
  · exact fun h => Bool.noConfusion (h (false,true) (false,false) trivial trivial rfl)

end NyeStack.ObservableRange
