import LinearMass

/-! Eliminate the recurrence by a polynomial identity. The two sides of
the signed invariant are kept separate, so no natural subtraction occurs. -/
namespace NyeStack.OrbitSign
open LinearMass
set_option genInjectivity false

variable {X : Type} (s : Scalar X)
def pos (a b : X) := s.add (s.mul a a) (s.mul a b)
def neg (_a b : X) := s.mul b b

theorem distribute (a b c : X) :
    s.mul (s.add a b) c = s.add (s.mul a c) (s.mul b c) := by
  rw [s.times,s.expand,s.times c a,s.times c b]

theorem polynomial (a b : X) :
    s.add (pos s b (s.add a b)) (pos s a b) =
    s.add (neg s a b) (neg s b (s.add a b)) := by
  unfold pos neg
  rw [s.assoc,← s.expand a a b,← distribute,s.commute b a]

theorem cancel (a b k : Nat) (e : a+k=b+k) : a = b := by
  induction k with
  | zero => exact e
  | succ k ih => exact ih (Nat.succ.inj e)

abbrev State := Nat × Nat
def step (x : State) : State := (x.2,x.1+x.2)
def P (x : State) := pos counts x.1 x.2
def N (x : State) := neg counts x.1 x.2
def Positive (x : State) := P x = N x + 1
def Negative (x : State) := N x = P x + 1

theorem turn (x : State) :
    P (step x) + P x = N (step x) + N x :=
  (polynomial counts x.1 x.2).trans (Nat.add_comm _ _)

theorem turnNegative (x : State) (h : Negative x) : Positive (step x) := by
  change N x = P x + 1 at h
  have e := turn x
  rw [h,Nat.add_comm (P x) 1,← Nat.add_assoc] at e
  exact cancel _ _ (P x) e

theorem turnPositive (x : State) (h : Positive x) : Negative (step x) := by
  change P x = N x + 1 at h
  have e := turn x
  rw [h,Nat.add_comm (N x) 1,← Nat.add_assoc] at e
  exact cancel _ _ (N x) e.symm

def orbit : Nat → State
  | 0 => (0,1)
  | n+1 => step (orbit n)

theorem alternating (n : Nat) : Negative (orbit (n+n)) ∧ Positive (orbit (n+n+1)) := by
  induction n with
  | zero => exact ⟨rfl,rfl⟩
  | succ n ih =>
    rw [Nat.succ_add]
    have h := turnPositive _ ih.2
    exact ⟨h,turnNegative _ h⟩

theorem necessary (n : Nat) : Negative (orbit n) ∨ Positive (orbit n) := by
  induction n with
  | zero => exact .inl rfl
  | succ n ih =>
    cases ih with
    | inl h => exact .inr (turnNegative _ h)
    | inr h => exact .inl (turnPositive _ h)

theorem unreachable (n : Nat) : orbit n ≠ (2,2) := by
  intro h
  have e := necessary n
  rw [h] at e
  cases e with
  | inl a => exact (show 4 ≠ 9 by decide) a
  | inr a => exact (show 8 ≠ 5 by decide) a

def zeroTest (x : State) := x.1*x.1 = x.1*x.2
theorem vacuous :
    zeroTest (orbit 0) ∧ zeroTest (orbit 1) ∧ ¬zeroTest (orbit 2) :=
  ⟨rfl,rfl,show 1 ≠ 2 by decide⟩

end NyeStack.OrbitSign
