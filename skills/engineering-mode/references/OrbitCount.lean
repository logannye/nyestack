/-!
A census gives one canonical object per row and a list of relabelings
reconstructing each labeled member once. The row weight counts distinct
labeled members. It need not equal the number of group elements.
-/
namespace NyeStack.OrbitCount
set_option genInjectivity false

variable {G X : Type}
structure Action (G X : Type) where
  act : G → X → X
  unit : G
  combine : G → G → G
  inverse : G → G
  identity : ∀ x, act unit x = x
  compose : ∀ a b x, act (combine a b) x = act a (act b x)
  restore : ∀ g x, act (inverse g) (act g x) = x

structure Orbit (G X : Type) where
  representative : X
  shifts : List G

variable (a : Action G X)
def extend (rep : X) (rest : List X) : List G → List X
  | [] => rest
  | g :: gs => a.act g rep :: extend rep rest gs

def census : List (Orbit G X) → List X
  | [] => []
  | row :: more => extend a row.representative (census more) row.shifts

def count (f : X → Nat) : List X → Nat
  | [] => 0
  | x :: xs => f x + count f xs

def grouped (f : X → Nat) : List (Orbit G X) → Nat
  | [] => 0
  | row :: more => row.shifts.length * f row.representative + grouped f more

def Invariant (f : X → Nat) := ∀ g x, f (a.act g x) = f x

theorem oneRow (f : X → Nat) (h : Invariant a f) (rep : X) (rest : List X) (gs : List G) :
    count f (extend a rep rest gs) = gs.length * f rep + count f rest := by
  induction gs with
  | nil => rw [List.length_nil,Nat.zero_mul,Nat.zero_add]; rfl
  | cons g gs ih =>
    change f (a.act g rep) + count f (extend a rep rest gs) = (gs.length+1) * f rep + _
    rw [h,ih,Nat.succ_mul,Nat.add_comm _ (f rep),Nat.add_assoc]

theorem recover (f : X → Nat) (h : Invariant a f) (rows : List (Orbit G X)) :
    count f (census a rows) = grouped f rows := by
  induction rows with
  | nil => rfl
  | cons row rest ih =>
    change count f (extend a row.representative (census a rest) row.shifts) = _
    rw [oneRow a f h,ih]
    rfl

theorem sameOrbit (key : X → X) (stable : ∀ g x, key (a.act g x) = key x)
    (back : X → G) (rewind : ∀ x, a.act (back x) (key x) = x)
    (x y : X) : key x = key y ↔ ∃ g, a.act g x = y := by
  constructor
  · intro h
    refine ⟨a.combine (back y) (a.inverse (back x)),?_⟩
    rw [a.compose]
    have z := a.restore (back x) (key x)
    rw [rewind] at z
    rw [z,h,rewind]
  · rintro ⟨g,rfl⟩
    exact (stable g _).symm

end NyeStack.OrbitCount
