# IntakeSymmetry

```lean
import InvariantTransfer

/-!
Reachability modulo a labeled observation. Lift each abstract event from
the current representative. No choice of global inverse is required.
-/
namespace NyeStack.Intake

set_option genInjectivity false
universe u v w l

/-- Every projected step is legal. Each legal step from a projected state
can in turn be realized from the particular state in hand. -/
structure EventCover {X : Type u} {Y : Type v} {L : Type l}
    (f : X → Y) (edge : X → L → X → Prop) (out : Y → L → Y → Prop) : Prop where
  push : ∀ x a z, edge x a z → out (f x) a (f z)
  lift : ∀ x a y, out (f x) a y → ∃ z, edge x a z ∧ f z = y

namespace EventCover

variable {X : Type u} {Y : Type v} {Z : Type w} {L : Type l}
variable {f : X → Y} {g : Y → Z}
variable {edge : X → L → X → Prop} {out : Y → L → Y → Prop} {last : Z → L → Z → Prop}

theorem compose (p : EventCover f edge out) (q : EventCover g out last) :
    EventCover (fun x => g (f x)) edge last where
  push x a z h := q.push _ _ _ (p.push x a z h)
  lift x a t h := by
    obtain ⟨y,hy,yt⟩ := q.lift (f x) a t h
    obtain ⟨z,hz,zy⟩ := p.lift x a y hy
    exact ⟨z,hz,(congrArg g zy).trans yt⟩

/-- The direct image of a labeled relation keeps the two endpoint witnesses together. -/
def imageEdge (v : X → Y) (e : X → L → X → Prop) (y : Y) (a : L) (t : Y) : Prop :=
  ∃ x z, v x = y ∧ e x a z ∧ v z = t

/-- The exact condition on fibers, including labels. -/
theorem image_iff :
    EventCover f edge (imageEdge f edge) ↔
      ∀ x z, f x = f z → ∀ a t, edge x a t → ∃ u, edge z a u ∧ f u = f t := by
  constructor
  · intro c x z eq a t h
    exact c.lift z a (f t) ⟨x,t,eq,h,rfl⟩
  · intro matchStep
    refine ⟨fun x a z h => ⟨x,z,rfl,h,rfl⟩, ?_⟩
    intro z a y h
    obtain ⟨x,t,hx,e,ht⟩ := h
    obtain ⟨u,hu,eq⟩ := matchStep x z hx a t e
    exact ⟨u,hu,eq.trans ht⟩

/-- A family of symmetries transitive on each fiber is enough. It need
not be finite or act freely. Group orbits are one specialization. -/
theorem ofSymmetries {G : Type w} (act : G → X → X)
    (within : ∀ g x, f (act g x) = f x)
    (across : ∀ x z, f x = f z → ∃ g, act g x = z)
    (preserve : ∀ g x a t, edge x a t → edge (act g x) a (act g t)) :
    EventCover f edge (imageEdge f edge) := by
  refine (image_iff (f := f) (edge := edge)).mpr ?_
  intro x z hz a t h
  obtain ⟨g,rfl⟩ := across x z hz
  exact ⟨act g t,preserve g x a t h,within g t⟩

end EventCover

namespace EventCover

open NyeStack.InvariantTransfer
variable {X Y : Type} {L : Type l}
variable {f : X → Y} {edge : X → L → X → Prop} {out : Y → L → Y → Prop}

/-- Forget the labels only for the state reachability question. -/
def system (e : X → L → X → Prop) (start : X → Prop) : System X :=
  ⟨start,fun x z => ∃ a, e x a z⟩

def image (v : X → Y) (p : X → Prop) (y : Y) : Prop := ∃ x, p x ∧ v x = y

theorem simulation (h : EventCover f edge out) (p : X → Prop) :
    Simulation (system edge p) (system out (image f p)) f where
  initial x hx := ⟨x,hx,rfl⟩
  forward x z hx := by
    obtain ⟨a,ha⟩ := hx
    exact ⟨a,h.push x a z ha⟩

/-- Every reachable image state has a reachable representative. Other
members of the same fiber can be unreachable. -/
theorem reached (h : EventCover f edge out) (p : X → Prop) (y : Y) :
    reachable (system out (image f p)) y ↔ image f (reachable (system edge p)) y := by
  constructor
  · let m := system out (image f p)
    have self : Simulation m m id := ⟨fun _ a => a,fun _ _ e => e⟩
    refine transport self (image f (reachable (system edge p))) ?_ ?_ y
    · intro t ht
      obtain ⟨x,hx,eq⟩ := ht
      exact ⟨x,startReached (system edge p) x hx,eq⟩
    · intro t z ht hz
      obtain ⟨x,hx,rfl⟩ := ht
      obtain ⟨a,ha⟩ := hz
      obtain ⟨s,hs,eq⟩ := h.lift x a z ha
      exact ⟨s,nextReached (system edge p) x s hx ⟨a,hs⟩,eq⟩
  · rintro ⟨x,hx,rfl⟩
    exact InvariantTransfer.trace (h.simulation p) x hx

/-- The observation equivalence must be supplied for each concrete state. -/
theorem safety (h : EventCover f edge out) (p ok : X → Prop) (q : Y → Prop)
    (read : ∀ x, ok x ↔ q (f x)) :
    (∀ x, reachable (system edge p) x → ok x) ↔
      ∀ y, reachable (system out (image f p)) y → q y := by
  constructor
  · intro concrete y hy
    obtain ⟨x,hx,rfl⟩ := (h.reached p y).mp hy
    exact (read x).mp (concrete x hx)
  · intro abstractSafe x hx
    exact (read x).mpr (abstractSafe (f x) ((h.reached p (f x)).mpr ⟨x,hx,rfl⟩))

/-- The first event uses up the resource. Erasing the state gives an
abstract self-loop that cannot be lifted from the spent state. -/
def oneShot (x : Bool) (_ : Unit) (z : Bool) := x = false ∧ z = true

theorem missingLift :
    ¬EventCover erase oneShot (imageEdge erase oneShot) := by
  intro h
  obtain ⟨_,bad,_⟩ := h.lift true () () ⟨false,true,rfl,⟨rfl,rfl⟩,rfl⟩
  exact Bool.false_ne_true bad.1.symm

theorem markedBit :
    ¬∃ observe : Unit → Bool, ∀ x, observe (erase x) = x := by
  rintro ⟨_,h⟩
  exact Bool.false_ne_true ((h false).symm.trans (h true))

end EventCover
end NyeStack.Intake
```
