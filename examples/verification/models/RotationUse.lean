import OrbitCount
import RingVote

namespace NyeStack.RotationUse
set_option genInjectivity false
open OrbitCount RingVote

inductive Shift | idle | west | half | east
open Shift
def slide : Shift → State → State
  | idle, x => x
  | west, (a,b,c,d) => (b,c,d,a)
  | half, (a,b,c,d) => (c,d,a,b)
  | east, (a,b,c,d) => (d,a,b,c)

def next : Shift → Shift
  | idle => west
  | west => half
  | half => east
  | east => idle

def plus : Shift → Shift → Shift
  | idle, x => x
  | west, x => next x
  | half, x => next (next x)
  | east, x => next (next (next x))

def reverse : Shift → Shift
  | idle => idle
  | west => east
  | half => half
  | east => west

def action : Action Shift State :=
  ⟨slide,idle,plus,reverse,fun _ => rfl,
    by intro g h x; cases g <;> cases h <;> rfl,
    by intro g x; cases g <;> rfl⟩

def catalog : State → State × Shift
  | (false,false,false,false) => ((false,false,false,false),idle)
  | (false,false,false,true) => ((false,false,false,true),idle)
  | (false,false,true,false) => ((false,false,false,true),west)
  | (false,false,true,true) => ((false,false,true,true),idle)
  | (false,true,false,false) => ((false,false,false,true),half)
  | (false,true,false,true) => ((false,true,false,true),idle)
  | (false,true,true,false) => ((false,false,true,true),west)
  | (false,true,true,true) => ((false,true,true,true),idle)
  | (true,false,false,false) => ((false,false,false,true),east)
  | (true,false,false,true) => ((false,false,true,true),east)
  | (true,false,true,false) => ((false,true,false,true),east)
  | (true,false,true,true) => ((false,true,true,true),east)
  | (true,true,false,false) => ((false,false,true,true),half)
  | (true,true,false,true) => ((false,true,true,true),half)
  | (true,true,true,false) => ((false,true,true,true),west)
  | (true,true,true,true) => ((true,true,true,true),idle)

def key (x : State) := (catalog x).1
def back (x : State) := (catalog x).2

theorem stable (g : Shift) (x : State) : key (action.act g x) = key x := by
  rcases x with ⟨a,b,c,d⟩
  cases a <;> cases b <;> cases c <;> cases d <;> cases g <;> rfl

theorem rewind (x : State) : action.act (back x) (key x) = x := by
  rcases x with ⟨a,b,c,d⟩
  cases a <;> cases b <;> cases c <;> cases d <;> rfl

theorem identifies (x y : State) : key x = key y ↔ ∃ g, slide g x = y :=
  sameOrbit action key stable back rewind x y

def full := [idle,west,half,east]
def rows : List (Orbit Shift State) :=
  [⟨empty,[idle]⟩,⟨(false,false,false,true),full⟩,
   ⟨(false,false,true,true),full⟩,⟨(false,true,false,true),[idle,west]⟩,
   ⟨(false,true,true,true),full⟩,⟨(true,true,true,true),[idle]⟩]

theorem once (x : State) : count (sameWord (word x)) (census action rows) = 1 := by
  rcases x with ⟨a,b,c,d⟩
  cases a <;> cases b <;> cases c <;> cases d <;> rfl

def twoVotes (x : State) := Weighted.score (votes x == 2)
theorem invariant : Invariant action twoVotes := by
  intro g x
  rcases x with ⟨a,b,c,d⟩
  cases a <;> cases b <;> cases c <;> cases d <;> cases g <;> rfl

theorem labeled : count twoVotes (census action rows) = 6 :=
  (recover action twoVotes invariant rows).trans rfl

theorem overcount :
    (census action rows).length = 16 ∧ rows.length * full.length ≠ 16 ∧
    ¬ Invariant action (sameWord 8) := by
  refine ⟨rfl,by decide,?_⟩
  intro h
  exact (by decide : (0:Nat) ≠ 1) (h west single)

end NyeStack.RotationUse
