import Ranked

/-! A second use of ordered transport. A compiler computes a constant offset and
forgets the visit count. The interpreter acts on a caller-supplied accumulator.
No equality of functions is assumed. -/
namespace NyeStack.Accumulator
open Ranked
set_option genInjectivity false

inductive Op where
  | keep | inc | seq | twice

def lang : Signature := ⟨Op,fun op =>
  match op with
  | .keep | .inc => 0
  | .seq => 2
  | .twice => 1⟩

abbrev Code := Tree lang

def compile : Algebra lang (Nat × Nat)
  | .keep, _ => (0,1)
  | .inc, _ => (1,1)
  | .seq, k =>
    let a := k ⟨0,by decide⟩
    let b := k ⟨1,by decide⟩
    (a.1 + b.1,a.2 + b.2 + 1)
  | .twice, k =>
    let a := k ⟨0,by decide⟩
    (a.1 + a.1,a.2 + a.2 + 1)

def execute : Algebra lang (Nat → Nat)
  | .keep, _ => fun n => n
  | .inc, _ => fun n => n+1
  | .seq, k => fun n => k ⟨1,by decide⟩ (k ⟨0,by decide⟩ n)
  | .twice, k => fun n => k ⟨0,by decide⟩ (k ⟨0,by decide⟩ n)

def invariant (a : Nat × Nat) (f : Nat → Nat) := ∀ n, f n = n + a.1

theorem composeOffset {x y : Nat × Nat} {f g : Nat → Nat}
    (a : invariant x f) (b : invariant y g) (n : Nat) :
    g (f n) = n + (x.1 + y.1) :=
  (b _).trans ((congrArg (· + y.1) (a n)).trans (Nat.add_assoc _ _ _))

theorem closed : Closed compile execute invariant := by
  intro op
  cases op <;> intro x y ih n
  · rfl
  · rfl
  · exact composeOffset (ih ⟨0,by decide⟩) (ih ⟨1,by decide⟩) n
  · exact composeOffset (ih ⟨0,by decide⟩) (ih ⟨0,by decide⟩) n

theorem correct (n : Nat) :
    Agrees compile execute (fun a => n+a.1) (fun f => f n) :=
  transport compile execute invariant _ _ closed (fun _ _ h => (h n).symm)

theorem client (t : Code) (n m : Nat) :
    fold execute t (n+m) = n + fold execute t m :=
  ((correct (n+m) t).symm.trans (Nat.add_assoc _ _ _)).trans
    (congrArg (Nat.add n) (correct m t))

def skip : Code := .node .keep Fin.elim0
def twice : Code := .node .twice (fun _ => skip)

theorem visitCountLost (n : Nat) :
    ¬Factors (fun t => fold execute t n) (fun t => (fold compile t).2) :=
  collision skip twice rfl (fun h => by
    have bad : true = false := congrArg (fun x => Nat.beq x 1) h
    cases bad)

theorem zeroSeedInsufficient :
    ¬(∀ f g : Nat → Nat, f 0 = g 0 → ∀ n, f n = g n) :=
  fun h => nomatch h id (fun _ => 0) rfl 1

end NyeStack.Accumulator
