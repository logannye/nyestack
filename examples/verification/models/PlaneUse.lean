import Projectors
/-!
The coordinate swap on a plane over three residues. The two projections
are half the sum and half the difference. Here one half is two.
-/
namespace NyeStack.PlaneUse
set_option genInjectivity false
open Projectors

inductive F where | z | o | t
open F

def next : F → F
  | z => o
  | o => t
  | t => z

def neg : F → F
  | z => z
  | o => t
  | t => o

def add : F → F → F
  | z,x => x
  | o,x => next x
  | t,x => next (next x)

def mul : F → F → F
  | z,_ => z
  | o,x => x
  | t,x => neg x

theorem commutative (x y : F) : add x y = add y x ∧ mul x y = mul y x := by
  cases x <;> cases y <;> exact ⟨rfl,rfl⟩

theorem arithmetic (x y a : F) :
    add (add x y) a = add x (add y a) ∧
    mul (mul x y) a = mul x (mul y a) ∧
    mul a (add x y) = add (mul a x) (mul a y) := by
  cases x <;> cases y <;> cases a <;> exact ⟨rfl,rfl,rfl⟩

theorem inverses (x : F) : add x (neg x) = z ∧ (x ≠ z → mul x x = o) := by
  cases x
  · exact ⟨rfl,fun h => False.elim (h rfl)⟩
  · exact ⟨rfl,fun _ => rfl⟩
  · exact ⟨rfl,fun _ => rfl⟩

abbrev V := F × F
def plus (x y : V) : V := (add x.1 y.1,add x.2 y.2)
def times (a : F) (x : V) : V := (mul a x.1,mul a x.2)
def reflect (x : V) : V := (x.2,x.1)
def coordinates : Nat → V → V
  | 0,x => let u := neg (add x.1 x.2); (u,u)
  | _+1,x => let u := neg (add x.1 (neg x.2)); (u,neg u)

theorem index (i : Nat) (h : i < 2) : i=0 ∨ i=1 := by
  cases i with
  | zero => exact .inl rfl
  | succ i =>
    cases i with
    | zero => exact .inr rfl
    | succ i => exact False.elim (Nat.not_lt_zero _ (Nat.lt_of_succ_lt_succ (Nat.lt_of_succ_lt_succ h)))

def plane : Family F V Unit where
  n := 2
  zero := (z,z)
  add := plus
  scalar := times
  act _ := reflect
  left _ := rfl
  right := by rintro ⟨x,y⟩; cases x <;> cases y <;> rfl
  p := coordinates
  vanishes := by intro i h; rcases index i h with rfl | rfl <;> rfl
  linear := by
    rintro i h ⟨x,y⟩ ⟨u,v⟩
    rcases index i h with rfl | rfl <;> cases x <;> cases y <;> cases u <;> cases v <;> rfl
  scales := by
    rintro i h a ⟨x,y⟩
    rcases index i h with rfl | rfl <;> cases a <;> cases x <;> cases y <;> rfl
  idem := by
    rintro i h ⟨x,y⟩
    rcases index i h with rfl | rfl <;> cases x <;> cases y <;> rfl
  separate := by
    rintro i j h k diff ⟨x,y⟩
    rcases index i h with rfl | rfl <;> rcases index j k with rfl | rfl
    · exact False.elim (diff rfl)
    · cases x <;> cases y <;> rfl
    · cases x <;> cases y <;> rfl
    · exact False.elim (diff rfl)
  commute := by
    rintro i h _ ⟨x,y⟩
    rcases index i h with rfl | rfl <;> cases x <;> cases y <;> rfl
  whole := by rintro ⟨x,y⟩; cases x <;> cases y <;> rfl

theorem recovers (x : V) :
    coherent plane (fun i => coordinates i x) ∧
    join plane (fun i => coordinates i x) = x ∧
    ∀ v, coherent plane v → join plane v = x → ∀ i, i < 2 → v i = coordinates i x :=
  direct plane x

theorem lines (v : V) :
    reflect (coordinates 0 v) = coordinates 0 v ∧
    reflect (coordinates 1 v) = times t (coordinates 1 v) ∧
    reflect (reflect v) = v := by
  obtain ⟨x,y⟩ := v
  cases x <;> cases y <;> exact ⟨rfl,rfl,rfl⟩

end NyeStack.PlaneUse
