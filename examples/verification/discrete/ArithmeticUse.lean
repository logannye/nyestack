import Generators

/-! Execute finite, zero-padded coefficient arrays on naturals. -/
namespace NyeStack.ArithmeticUse
set_option genInjectivity false
open Convolution

def takeAway (a : Nat) : Nat → Nat
  | 0 => a
  | n+1 => (takeAway a n).pred

theorem previous (a n : Nat) : takeAway (a+1) (n+1) = takeAway a n := by
  induction n with
  | zero => rfl
  | succ n ih => exact congrArg Nat.pred ih

theorem cancel (a b : Nat) : takeAway (a+b) b = a := by
  induction b with
  | zero => rfl
  | succ n ih => exact (previous (a+n) n).trans ih

def coeff : Coeff Nat where
  zero := 0
  add := Nat.add
  mul := Nat.mul
  sub := takeAway
  eq := Eq
  refl _ := rfl
  sym := Eq.symm
  trans := Eq.trans
  sum h k := by cases h; cases k; rfl
  prod h k := by cases h; cases k; rfl
  diff h k := by cases h; cases k; rfl
  undo := cancel
  empty := Nat.zero_add
  absorb := Nat.zero_mul
  plus := Nat.add_comm
  times := Nat.mul_comm
  assoc := Nat.add_assoc
  distribute a b c := by
    change (a+b)*c = a*c + b*c
    rw [Nat.mul_comm (a+b),Nat.mul_add,Nat.mul_comm c a,Nat.mul_comm c b]

def poly : Series Nat
  | 0 => 1
  | 1 => 1
  | 2 => 1
  | _+3 => 0

def central := conv coeff (low coeff 2 poly) (high 2 poly)

theorem overlapTerm (k : Nat) : fast coeff k poly poly 2 = 3 :=
  Eq.trans (correct coeff k poly poly 2) rfl

theorem overwrite : central 0 + central 0 = 2 ∧ central 0 + central 0 ≠ conv coeff poly poly 2 :=
  ⟨rfl,show (2:Nat) ≠ 3 by decide⟩

open Generators
def source (x : Bool) : Expr Nat Bool :=
  if x then .variableAt true else .variableAt false
def target : Expr Nat Bool := .product (.variableAt false) (.variableAt true)

theorem oneTerm : Certifies coeff source target [(false,.variableAt true)] :=
  fun e => Nat.mul_comm (e false) (e true)

theorem useTerm (e : Bool → Nat) (p : e false = 0) (q : e true = 0) :
    e false * e true = 0 :=
  transfer coeff e source _ _ oneTerm (by intro b; cases b; exact p; exact q)

end NyeStack.ArithmeticUse
