import Weighted
/-!
Compile a law on update events, including distinct events with the same
effect. The stopped kernel counts a visit at time zero and any later visit
through the deadline. Each row uses the same positive integer scale.
-/
namespace NyeStack.Deadline
set_option genInjectivity false
open Weighted

variable {S E : Type}

def compile (events : Law E) (update : S → E → S) : Kernel S S where
  atRow x := mix events (deterministic (update x))
  denominator := mass events.rows
  nonzero := events.positive
  common x := by
    change mass (pool _ _) = _
    rw [normalization]
    exact (Nat.mul_comm 1 _).trans (Nat.zero_add _)

theorem eventLaw (events : Law E) (update : S → E → S) (x : S) (pay : S → Nat) :
    expectation ((compile events update).atRow x) pay =
    expectation events (fun a => pay (update x a)) := image events _ pay

def stop (hit : S → Bool) (update : S → E → S) (x : S) (a : E) : S :=
  if hit x then x else update x a

variable (k : Kernel S S)

def distribution (x : S) : Nat → Law S
  | 0 => pure x
  | n + 1 => mix (distribution x n) k

def value (f : S → Nat) : Nat → S → Nat
  | 0 => f
  | n + 1 => value (fun x => integral f (k.atRow x).rows) n

theorem exactValue (n : Nat) (x : S) (f : S → Nat) :
    expectation (distribution k x n) f = (value k f n x, k.denominator^n) := by
  induction n generalizing f with
  | zero =>
    change (1 * f x + 0,1) = (f x,1)
    rw [Nat.mul_comm 1, Nat.mul_one]
    rfl
  | succ n ih =>
    rw [distribution, expectationMix]
    have h := ih (fun y => integral f (k.atRow y).rows)
    have a := congrArg Prod.fst h
    have b := congrArg Prod.snd h
    change integral _ (distribution k x n).rows = value k _ n x at a
    change mass (distribution k x n).rows = k.denominator^n at b
    change (integral (fun y => integral f (k.atRow y).rows) (distribution k x n).rows,
            k.denominator * mass (distribution k x n).rows) =
            (value k (fun y => integral f (k.atRow y).rows) n x,k.denominator^n * k.denominator)
    rw [a,b,Nat.mul_comm k.denominator]

def run (move : S → E → S) : S → List E → S
  | x, [] => x
  | x, a :: rest => run move (move x a) rest

def visits (hit : S → Bool) (move : S → E → S) : S → List E → Bool
  | x, [] => hit x
  | x, a :: rest => hit x || visits hit move (move x a) rest

theorem stopped (hit : S → Bool) (move : S → E → S) (x : S) (events : List E) :
    hit (run (stop hit move) x events) = visits hit move x events := by
  induction events generalizing x with
  | nil => rfl
  | cons a rest ih =>
    rw [run,visits,ih]
    cases h : hit x with
    | false =>
      have e : stop hit move x a = move x a := by rw [stop,h]; rfl
      rw [e]
      rfl
    | true =>
      have e : stop hit move x a = x := by rw [stop,h]; rfl
      rw [e]
      cases rest <;> rw [visits,h] <;> rfl

end NyeStack.Deadline
