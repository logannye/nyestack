import Weighted
/-!
A shared finite input contains two binary drives and a switch. The
intervention changes only the first output. The second output can copy
that output, use its own drive, or use the original first drive.
-/
namespace NyeStack.Counterfactual
set_option genInjectivity false
open Weighted
abbrev Input := Bool × Bool × Bool
abbrev Outputs := Bool × Bool
inductive Mechanism where | copy | remove | common
open Mechanism

def pair (m : Mechanism) (flip : Bool) (u : Input) : Outputs :=
  let (x,y,c) := u
  let a := if flip then !x else x
  (a,if c then (match m with | copy => a | remove => y | common => x) else y)

def agree (p : Outputs) := score (p.1 == p.2)
def count (p : Law Input) (m : Mechanism) (flip : Bool) (f : Outputs → Nat) :=
  expectation p (fun u => f (pair m flip u))

theorem coincident (p : Law Input) (f : Outputs → Nat) :
    count p copy false f = count p common false f := rfl

theorem separate (p : Law Input) (test : Outputs → Nat)
    (gap : count p copy true test ≠ count p common true test) :
    (∀ f, count p copy false f = count p common false f) ∧
      ¬∀ f, count p copy true f = count p common true f :=
  ⟨coincident p,fun h => gap (h test)⟩

/-- Product masses (1,3), (1,3), (1,1) in lexicographic order. -/
def drive : Law Input :=
  ⟨[((false,false,false),1),((false,false,true),1),
    ((false,true,false),3),((false,true,true),3),
    ((true,false,false),3),((true,false,true),3),
    ((true,true,false),9),((true,true,true),9)],by decide⟩

theorem weights (x y c : Bool) :
    integral (fun u : Input => score ((u.1 == x) && (u.2.1 == y) && (u.2.2 == c))) drive.rows =
    (if x then 3 else 1) * (if y then 3 else 1) := by
  cases x <;> cases y <;> cases c <;> rfl

theorem matched :
    count drive copy false agree = (26,32) ∧ count drive remove false agree = (20,32) ∧
    (20:Nat) < 24 ∧ (24:Nat) ≤ 26 := ⟨rfl,rfl,by decide,by decide⟩

theorem flipped :
    count drive copy true agree = (22,32) ∧ count drive common true agree = (6,32) :=
  ⟨rfl,rfl⟩

theorem detected :
    (∀ f, count drive copy false f = count drive common false f) ∧
      ¬∀ f, count drive copy true f = count drive common true f := by
  apply separate drive agree
  rw [flipped.1,flipped.2]
  exact fun e => (by decide : (22:Nat) ≠ 6) (congrArg Prod.fst e)

def constant := pure (true,true,true)

theorem confounded :
    count constant copy false agree = (1,1) ∧
    count constant remove false agree = (1,1) ∧
    count drive remove false agree = (20,32) ∧ (20:Nat) < 24 := ⟨rfl,rfl,rfl,by decide⟩

end NyeStack.Counterfactual
