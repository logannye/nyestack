import Weighted

/-!
Independent draws from a finite conditional law. Mark one target mode.
The event and its complement are represented by their exact weights.
A missing mode remains in the target list even when its weight is zero.
-/
namespace NyeStack.Draws
set_option genInjectivity false
open Weighted

abbrev Trace := List (Option Bool)

def draw (x y : Nat) (b : Bool) (f : Trace → Nat) (past : Trace) : Nat → Nat
  | 0 => f past
  | n+1 => x * draw x y b f (none :: past) n + y * draw x y b f (some b :: past) n

def seen : Trace → Bool
  | [] => false
  | none :: rest => seen rest
  | some _ :: _ => true

def indicator (t : Trace) := if seen t then 1 else 0
def hits (x y n : Nat) := draw x y true indicator [] n

theorem spread (x y a : Nat) : x * a + y * a = (x+y)*a := by
  rw [Nat.mul_comm (x+y),Nat.mul_add,Nat.mul_comm a x,Nat.mul_comm a y]

theorem known (x y n : Nat) (past : Trace) (s : seen past = true) :
    draw x y true indicator past n = (x+y)^n := by
  induction n generalizing past with
  | zero =>
    change indicator past = 1
    unfold indicator
    rw [s]
    rfl
  | succ n ih =>
    rw [draw,ih (none :: past) s,ih _ rfl,spread,Nat.pow_succ,Nat.mul_comm]

theorem partition (x y n : Nat) (past : Trace) (s : seen past = false) :
    draw x y true indicator past n + x^n = (x+y)^n := by
  induction n generalizing past with
  | zero =>
    change indicator past + 1 = 1
    unfold indicator
    rw [s]
    rfl
  | succ n ih =>
    rw [draw,known x y n (some true :: past) rfl,Nat.pow_succ,Nat.pow_succ,Nat.mul_comm (x^n),
      Nat.add_assoc,Nat.add_comm (y * _),← Nat.add_assoc,← Nat.mul_add,ih (none :: past) s,
      spread,Nat.mul_comm]

theorem coverage (x y n : Nat) (_positive : 0 < x+y) :
    hits x y n + x^n = (x+y)^n := partition x y n [] rfl

variable {X : Type}
def weight (r : Rows X) (p : X → Bool) := integral (fun a => if p a then 1 else 0) r

theorem complement (r : Rows X) (p : X → Bool) :
    weight r (fun a => !(p a)) + weight r p = mass r := by
  induction r with
  | nil => rfl
  | cons row rest ih =>
    obtain ⟨a,w⟩ := row
    change w * (if !(p a) then 1 else 0) + weight rest (fun a => !(p a)) +
      (w * (if p a then 1 else 0) + weight rest p) = w * 1 + mass rest
    rw [Nat.add_assoc,← Nat.add_assoc (weight _ _),Nat.add_comm (weight _ _),
      Nat.add_assoc _ (weight _ _),ih]
    cases p a with
    | true => exact Nat.zero_add _
    | false => rw [show w * (if false then 1 else 0) = 0 from rfl,Nat.zero_add]; rfl

theorem mode (p : Law X) (test : X → Bool) (n : Nat) :
    let x := weight p.rows (fun a => !(test a))
    let y := weight p.rows test
    hits x y n + x^n = (mass p.rows)^n := by
  have h := complement p.rows test
  exact (partition _ _ n [] rfl).trans (congrArg (fun z => z^n) h)

def letter (prompt bit : Bool) := (prompt,bit)
def count (s : Bool → Bool → Bool × Bool) (a : Bool × Bool) :=
  let w := fun x => if x = a then 1 else 0
  w (s false false) + w (s false true) + w (s true false) + w (s true true)
def exchanged (p b : Bool) := letter (!p) b

theorem promptLoss :
    (∀ a, count exchanged a = count letter a) ∧
    (∀ p b, (exchanged p b).1 ≠ p) ∧ hits 2 0 4 = 0 ∧ hits 1 1 4 = 15 := by
  constructor
  · rintro ⟨p,b⟩
    cases p <;> cases b <;> rfl
  · exact ⟨fun p b => by cases p <;> cases b <;> decide,rfl,rfl⟩

theorem skewed : hits 1 3 4 + hits 3 1 4 = 430 ∧ hits 0 1 4 + hits 1 0 4 = 1 :=
  ⟨rfl,rfl⟩

end NyeStack.Draws
