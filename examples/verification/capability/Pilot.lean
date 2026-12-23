import Capability
import Replay
import Projection
import Kinetic

/-! One contract, three independently specified observations. -/
namespace NyeStack.Pilot

structure Problem (X M Q : Type) where
  allowed : X → Prop
  see : X → M
  want : X → Q

namespace Problem
variable {X M Q : Type} (p : Problem X M Q)

def Works (f : M → Q) : Prop := ∀ x, p.allowed x → f (p.see x) = p.want x

abbrev Split (x y : X) : Prop :=
  p.allowed x ∧ p.allowed y ∧ p.see x = p.see y ∧ p.want x ≠ p.want y

theorem denies {x y} (w : p.Split x y) : ¬ ∃ f, p.Works f := by
  obtain ⟨a,b,c,d⟩ := w
  exact fun ⟨f,h⟩ => d (((h x a).symm.trans (congrArg f c)).trans (h y b))

def obstruction : Spec where
  Input := Unit
  pre _ := True
  Out _ := Unit
  post _ _ := ¬ ∃ f, p.Works f

def checker [DecidableEq M] [DecidableEq Q] [DecidablePred p.allowed] :
    p.obstruction.Checker where
  Witness _ _ := X × X
  test _ _ w := decide (p.allowed w.1 ∧ p.allowed w.2 ∧
    p.see w.1 = p.see w.2 ∧ p.want w.1 ≠ p.want w.2)
  sound _ _ w _ h := p.denies (x := w.1) (y := w.2) (of_decide_eq_true h)

def repaired : Spec where
  Input := Unit
  pre _ := True
  Out _ := M → Q
  post _ := p.Works

def recover (f : M → Q) (h : p.Works f) : p.repaired.Method := fun _ => ⟨f,h⟩
end Problem

namespace History
open Replay

def lost : Problem (List Nat) (Option (Nat × Nat)) (Option (Nat × Nat)) where
  allowed _ := True
  see xs := visible exampleValue (advance 0 xs)
  want xs := visible exampleValue (advance (advance 0 xs) [1])

theorem deletion : ¬ ∃ f, lost.Works f := by
  apply lost.denies (x := [2]) (y := [])
  refine ⟨trivial,trivial,resurrection.1,?_⟩
  intro e
  have bad := resurrection.2.1.symm.trans (e.trans resurrection.2.2)
  cases bad

def retained (events : List Nat) : Problem (List Nat) Nat (Option (Nat × Nat)) where
  allowed _ := True
  see := advance 0
  want xs := visible exampleValue (advance 0 (xs ++ events))

def resumeAt (events : List Nat) : (retained events).repaired.Method :=
  (retained events).recover (fun r => visible exampleValue (advance r events))
    (fun xs _ => congrArg (visible exampleValue) (resume xs events))
end History

namespace Gas
open Kinetic
def fiber : Problem (List Int) (Nat × Int × Int) Int :=
  ⟨fun v => measured v = (10,0,40),measured,flux⟩

theorem missingMoment : ¬ ∃ f, fiber.Works f := by
  apply fiber.denies (x := left) (y := right)
  refine ⟨sameData.1,sameData.2,sameData.1.trans sameData.2.symm,?_⟩
  intro e
  have bad : (0 : Int) = 120 := differentFlux.1.symm.trans (e.trans differentFlux.2)
  exact absurd bad (by decide)

def restrictedGas : Problem (List Int) (Nat × Int × Int) Int :=
  ⟨fun v => ∀ x ∈ v, x = -2 ∨ x = 2,measured,flux⟩

def linear : restrictedGas.repaired.Method :=
  restrictedGas.recover (fun m => 4 * m.2.1) (fun v h => (restricted v h).symm)

instance : DecidablePred fiber.allowed := fun v => inferInstanceAs (Decidable (measured v = (10,0,40)))
instance : DecidablePred restrictedGas.allowed :=
  fun v => inferInstanceAs (Decidable (∀ x ∈ v, x = -2 ∨ x = 2))

theorem accepted : (fiber.checker.submit ⟨(),trivial⟩ () (left,right)).isSome = true := by decide
theorem changedDomain :
    (restrictedGas.checker.submit ⟨(),trivial⟩ () (left,right)).isSome = false := by decide
end Gas

namespace Ring
abbrev State := Bool × Bool × Bool × Bool

/-- Choose one site and copy its clockwise neighbor. Keep repeated successors. -/
def row : State → List State
  | (a,b,c,d) => [(b,b,c,d),(a,c,c,d),(a,b,d,d),(a,b,c,a)]

def ones : State → Nat
  | (a,b,c,d) => a.toNat + b.toNat + c.toNat + d.toNat

def one (s : State) : Bool := ones s == 1

def votes : Problem State Nat Nat :=
  ⟨fun _ => True,ones,fun x => ((row x).filter one).length⟩

theorem oneTick : ¬ ∃ f, votes.Works f := by
  apply votes.denies (x := (false,false,true,true)) (y := (false,true,false,true))
  exact ⟨trivial,trivial,rfl,by decide⟩

/-- At two votes, unlike adjacent pairs distinguish the two orbits. -/
inductive Block where
  | zero | one | adjacent | alternating | three | four
  deriving DecidableEq

def block (s : State) : Block :=
  match ones s with
  | 0 => .zero
  | 1 => .one
  | 2 => if s.1 = s.2.2.1 then .alternating else .adjacent
  | 3 => .three
  | _ => .four

open Block in
def reduced : Block → List Block
  | .zero => [zero,zero,zero,zero]
  | .one => [.one,.one,zero,adjacent]
  | .adjacent => [adjacent,adjacent,.one,three]
  | .alternating => [.one,.one,three,three]
  | .three => [three,three,adjacent,four]
  | .four => [four,four,four,four]

def event (b : Block) : Bool := decide (b = .one)

theorem rows (s : State) : (row s).length = 4 ∧
    (reduced (block s)).length = 4 ∧ one s = event (block s) ∧
    ∀ b, ((row s).map block).count b = (reduced (block s)).count b := by
  obtain ⟨a,b,c,d⟩ := s
  cases a <;> cases b <;> cases c <;> cases d <;>
    refine ⟨rfl,rfl,rfl,fun t => ?_⟩ <;> cases t <;> decide

def reach (n : Nat) : Problem State Block Nat :=
  ⟨fun _ => True,block,Projection.hits row one 4 n⟩

def compact (n : Nat) : (reach n).repaired.Method :=
  (reach n).recover (Projection.hits reduced event 4 n) fun s _ =>
    (Projection.preserve row reduced block one event (fun x => (rows x).2.2.2)
      (fun x => (rows x).2.2.1) 4 n s).symm
end Ring
end NyeStack.Pilot
