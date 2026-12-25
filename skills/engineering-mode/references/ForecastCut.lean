import Sufficiency
/-!
A requested output can be factored at a nondeterministic intermediate
state. A selected continuation supplies a value, not a uniqueness
proof. All other continuations need only agree on the requested output
at reachable states. This permits different types on each side.
-/
namespace NyeStack.ForecastCut
set_option genInjectivity false
open Sufficiency
variable {X Y Z M V : Type}
variable (live : X → Prop) (step : X → Y → Prop) (tail : Y → Z → Prop)
variable (readout : Z → V) (goal : X → V)

def reached (y : Y) := ∃ x, live x ∧ step x y
def edge (e : X × Y) := live e.1 ∧ step e.1 e.2
def Exact := ∀ x, live x → ∀ y, step x y → ∀ z, tail y z → readout z = goal x

def Consistent (value : Y → V) := ∀ y, reached live step y →
  ∀ z, tail y z → readout z = value y

def Predicts (value : Y → V) := ∀ x, live x → ∀ y, step x y → value y = goal x

theorem split (select : Y → Z) (ok : ∀ y, reached live step y → tail y (select y)) :
    Exact live step tail readout goal ↔
    Predicts live step goal (fun y => readout (select y)) ∧
    Consistent live step tail readout (fun y => readout (select y)) := by
  constructor
  · intro h
    constructor
    · exact fun x a y e => h x a y e _ (ok y ⟨x,a,e⟩)
    · rintro y ⟨x,a,e⟩ z t
      exact (h x a y e z t).trans (h x a y e _ (ok y ⟨x,a,e⟩)).symm
  · rintro ⟨a,b⟩ x l y e z t
    exact (b y ⟨x,l,e⟩ z t).trans (a x l y e)

def route (view : Y → M) (e : X × Y) := view e.2
def request (goal : X → V) (e : X × Y) := goal e.1
def Shared (view : Y → M) :=
  ∃ d : M → V, Predicts live step goal (fun y => d (view y)) ∧
    Consistent live step tail readout (fun y => d (view y))

theorem decode (view : Y → M) (r : Representatives (edge live step) (route view))
    (fallback : V) :
    Shared live step tail readout goal view ↔
      Exact live step tail readout goal ∧
      Refines (edge live step) (route view) (request goal) := by
  constructor
  · rintro ⟨d,p,c⟩
    refine ⟨fun x a y e z h => (c y ⟨x,a,e⟩ z h).trans (p x a y e),?_⟩
    intro i j u v t
    exact (p i.1 u.1 i.2 u.2).symm.trans
      ((congrArg d t).trans (p j.1 v.1 j.2 v.2))
  · rintro ⟨h,s⟩
    let d := recover _ _ r _ fallback s
    have p : Predicts live step goal (fun y => d.run (view y)) :=
      fun x a y e => d.valid (x,y) ⟨a,e⟩
    refine ⟨d.run,p,?_⟩
    rintro y ⟨x,a,e⟩ z t
    exact (h x a y e z t).trans (p x a y e).symm

theorem sufficient (h : Exact live step tail readout goal)
    (select : Y → Z) (ok : ∀ y, reached live step y → tail y (select y)) :
    Shared live step tail readout goal (fun y => readout (select y)) :=
  ⟨fun v => v,(split live step tail readout goal select ok).mp h⟩

theorem lower (view : Y → M) (h : Shared live step tail readout goal view)
    (select : Y → Z) (ok : ∀ y, reached live step y → tail y (select y)) :
    Refines (reached live step) view (fun y => readout (select y)) := by
  obtain ⟨d,_,s⟩ := h
  intro i j a b e
  exact (s i a _ (ok i a)).trans ((congrArg d e).trans (s j b _ (ok j b)).symm)

theorem coarse (h : Exact live step tail readout goal)
    (select : Y → Z) (ok : ∀ y, reached live step y → tail y (select y))
    (view : Y → M) (r : Representatives (reached live step) view) (fallback : V) :
    Shared live step tail readout goal view ↔
    Refines (reached live step) view (fun y => readout (select y)) := by
  refine ⟨fun q => lower live step tail readout goal view q select ok,?_⟩
  intro s
  let d := recover _ _ r _ fallback s
  have w : ∀ y, reached live step y → d.run (view y) = readout (select y) := d.valid
  obtain ⟨p,c⟩ := (split live step tail readout goal select ok).mp h
  exact ⟨d.run,fun x a y e => (w y ⟨x,a,e⟩).trans (p x a y e),
    fun y a z e => (c y a z e).trans (w y a).symm⟩

theorem missing :
    Predicts (fun _ : Bool => True) (fun _ y => y = false)
      (fun _ => false) (fun y => y) ∧
    ¬ Exact (fun _ : Bool => True) (fun _ y => y = false)
      (fun _ _ : Bool => True) (fun z => z) (fun _ => false) :=
  ⟨fun _ _ _ e => e,fun h => Bool.noConfusion (h false trivial false rfl true trivial)⟩

end NyeStack.ForecastCut
