import Weighted
/-!
Each positive channel has an integrated mark on the same exact grid
in both races. A waiting time times the rate equals that mark. The
tapes below have unique winners. An observation at the end of the
tape with no hit is kept distinct from a hit at zero elapsed time.
-/
namespace NyeStack.RaceClock
set_option genInjectivity false
open Weighted
variable {X A E : Type}

structure Race (X A E : Type) where
  same : ∀ a b : A, Decidable (a = b)
  rate : X → A → Nat
  positive : ∀ x a, 0 < rate x a
  wait : X → E → A → Nat
  take : X → E → A
  unique : ∀ x e a, take x e ≠ a → wait x e (take x e) < wait x e a

structure Matched (r s : Race X A E) (c : Nat) : Prop where
  speed : 0 < c
  rates : ∀ x a, s.rate x a = r.rate x a * c
  marks : ∀ x e a, r.rate x a * r.wait x e a = s.rate x a * s.wait x e a

variable {r s : Race X A E} {c : Nat}

theorem clock (p : Matched r s c) (x : X) (e : E) (a : A) :
    r.wait x e a = c * s.wait x e a := by
  have eq := p.marks x e a
  rw [p.rates,regroup] at eq
  exact Nat.le_antisymm (Nat.le_of_mul_le_mul_left (Nat.le_of_eq eq) (r.positive x a))
    (Nat.le_of_mul_le_mul_left (Nat.le_of_eq eq.symm) (r.positive x a))

theorem winner (p : Matched r s c) (x : X) (e : E) :
    r.take x e = s.take x e := by
  cases r.same (r.take x e) (s.take x e) with
  | isTrue h => exact h
  | isFalse diff =>
    have faster := Nat.mul_lt_mul_of_pos_left (s.unique x e _ (Ne.symm diff)) p.speed
    have lt := r.unique x e _ diff
    rw [clock p,clock p] at lt
    exact False.elim (Nat.lt_irrefl _ (Nat.lt_trans faster lt))

def stretch (c : Nat) : Option Nat → Option Nat
  | none => none
  | some t => some (c*t)

def after (t : Nat) : Option Nat → Option Nat
  | none => none
  | some u => some (t+u)

variable (jump : X → A → X) (goal : X → Bool)
def arrival (race : Race X A E) (x : X) : List E → Option Nat
  | [] => if goal x then some 0 else none
  | e :: es => if goal x then some 0 else
      after (race.wait x e (race.take x e)) (arrival race (jump x (race.take x e)) es)

theorem additive (a b : Nat) (z : Option Nat) :
    after (a*b) (stretch a z) = stretch a (after b z) := by
  cases z with
  | none => rfl
  | some t => exact congrArg some (Nat.mul_add a b t).symm

theorem passage (p : Matched r s c) (x : X) (es : List E) :
    arrival jump goal r x es = stretch c (arrival jump goal s x es) := by
  induction es generalizing x with
  | nil => cases h : goal x <;> rw [arrival,arrival,h] <;> rfl
  | cons e es ih =>
    rw [arrival,arrival]
    split
    · rfl
    · rw [winner p,clock p,ih,additive]

theorem law (p : Matched r s c) (seeds : Law (X × List E)) (read : Option Nat → Nat) :
    expectation (mix seeds (deterministic (fun z => arrival jump goal r z.1 z.2))) read =
    expectation (mix seeds (deterministic (fun z => stretch c (arrival jump goal s z.1 z.2)))) read := by
  rw [image,image]
  apply congrArg (fun n => (n,mass seeds.rows))
  generalize seeds.rows = xs
  induction xs with
  | nil => rfl
  | cons z xs ih =>
    obtain ⟨⟨x,es⟩,w⟩ := z
    change w * read (arrival jump goal r x es) + _ =
      w * read (stretch c (arrival jump goal s x es)) + _
    rw [passage jump goal p,ih]

end NyeStack.RaceClock
