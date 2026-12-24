import LinearMass

/-!
Geometric fiber of X² minus a parameter in a splitting domain.
The supplier gives a root after the desired base change. Formal
multiplicity uses equality of all coefficients of two monic quadratics.
-/
namespace NyeStack.Quadratic
set_option genInjectivity false
open LinearMass

structure Domain (X : Type) extends Scalar X where
  neg : X → X
  cancel : ∀ a, add a (neg a) = zero
  integral : ∀ a b, mul a b = zero → a = zero ∨ b = zero
  nontrivial : one ≠ zero

variable {X : Type} (s : Domain X)

def square (x : X) := s.mul x x
def two := s.add s.one s.one

/-- Vieta coordinates of the monic quadratic with roots a and b. -/
def Factors (t a b : X) := s.add a b = s.zero ∧ s.mul a b = s.neg t
def Double (t : X) := ∃ r, Factors s t r r

theorem uniqueNeg (a b : X) (h : s.add a b = s.zero) : b = s.neg a := by
  have t := congrArg (s.add (s.neg a)) h
  rw [← s.assoc,s.commute _ a,s.cancel,s.empty,s.commute,s.empty] at t
  exact t

theorem twice (x : X) : s.neg (s.neg x) = x := by
  apply Eq.symm
  apply uniqueNeg
  rw [s.commute,s.cancel]

theorem difference (a b : X) (h : s.add a (s.neg b) = s.zero) : a = b :=
  (uniqueNeg s _ _ ((s.commute _ _).trans h)).trans (twice s b)

theorem productNeg (a b : X) : s.mul a (s.neg b) = s.neg (s.mul a b) := by
  apply uniqueNeg
  rw [← s.expand,s.cancel,s.absorb]

theorem factor (x r : X) :
    s.mul (s.add x r) (s.add x (s.neg r)) =
    s.add (square s x) (s.neg (square s r)) := by
  rw [s.expand,s.times _ x,s.expand,s.times _ (s.neg r),s.expand,
    s.times (s.neg r) x,s.times (s.neg r) r,productNeg,productNeg,
    s.assoc,← s.assoc (s.mul x r),s.cancel,s.empty]
  rfl

theorem opposite (x : X) : square s (s.neg x) = square s x := by
  unfold square
  rw [productNeg,s.times,productNeg,twice]

theorem roots (t r : X) (h : square s r = t) (x : X) :
    square s x = t ↔ x = r ∨ x = s.neg r := by
  constructor
  · intro e
    have z := factor s x r
    rw [e,h,s.cancel] at z
    cases s.integral _ _ z with
    | inl a => exact .inr (uniqueNeg s _ _ ((s.commute _ _).trans a))
    | inr b => exact .inl (difference s _ _ b)
  · intro e
    cases e with
    | inl a => rw [a,h]
    | inr b => rw [b,opposite,h]

theorem equalPair (r : X) :
    r = s.neg r ↔ two s = s.zero ∨ square s r = s.zero := by
  have p : s.mul r (two s) = s.add r r := by unfold two; rw [s.expand,s.unit]
  constructor
  · intro h
    have z := s.integral _ _ (p.trans ((congrArg (s.add r) h).trans (s.cancel r)))
    cases z with
    | inl a => exact .inr (by unfold square; rw [a,s.absorb])
    | inr b => exact .inl b
  · intro h
    apply uniqueNeg
    rw [← p]
    cases h with
    | inl a => rw [a,s.absorb]
    | inr b =>
      have e : r = s.zero := Or.elim (s.integral _ _ b) id id
      rw [e,s.times,s.absorb]

theorem decomposition (t r : X) (h : square s r = t) : Factors s t r (s.neg r) :=
  ⟨s.cancel r,(productNeg s r r).trans (congrArg s.neg h)⟩

theorem multiplicity (t r : X) (h : square s r = t) :
    Double s t ↔ two s = s.zero ∨ t = s.zero := by
  constructor
  · rintro ⟨a,h1,h2⟩
    have same := uniqueNeg s a a h1
    have rt : square s a = t := by
      have z := congrArg (s.mul a) same
      rw [productNeg] at z
      exact (twice s _).symm.trans ((congrArg s.neg (z.symm.trans h2)).trans (twice s t))
    have test := (equalPair s a).mp same
    rw [rt] at test
    exact test
  · intro e
    have b := decomposition s _ _ h
    rw [← h] at e
    have same := (equalPair s r).mpr e
    rw [← same] at b
    exact ⟨r,b⟩

theorem classify (t r : X) (h : square s r = t) :
    Factors s t r (s.neg r) ∧
    (∀ x, square s x = t ↔ x = r ∨ x = s.neg r) ∧
    (Double s t ↔ two s = s.zero ∨ t = s.zero) ∧
    (r = s.neg r ↔ two s = s.zero ∨ t = s.zero) := by
  refine ⟨decomposition s t r h,roots s t r h,multiplicity s t r h,?_⟩
  have a := equalPair s r
  rw [h] at a
  exact a

def rational (p t : Nat) := (List.range p).filter (fun x => decide (x*x % p = t))
def repeated (p t : Nat) := (rational p t).filter (fun x => decide (2*x % p = 0))

/-- In the algebra F5[U] / (U² - 2) the coordinate pair represents a+bU. -/
def extend (a b : Nat) := ((a*a + 2*b*b)%5,(2*a*b)%5)

theorem extension :
    rational 5 2 = [] ∧ extend 0 1 = (2,0) ∧ extend 0 4 = (2,0) ∧
    rational 5 1 = [1,4] ∧ repeated 5 0 = [0] ∧
    repeated 2 0 = [0] ∧ repeated 2 1 = [1] :=
  ⟨rfl,rfl,rfl,rfl,rfl,rfl,rfl⟩

end NyeStack.Quadratic
