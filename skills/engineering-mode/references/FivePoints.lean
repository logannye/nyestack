import HittingSet
/-! Specialize the coefficient theorem to five elements. The nonzero
polynomial x⁵−x vanishes at all five. Its six coefficients exceed
the allowed count. A separate quadratic exposes a missing third test. -/
namespace NyeStack.FivePoints
set_option genInjectivity false
open LinearMass HittingSet

inductive F where
  | zero | one | two | three | four

def inc : F → F
  | .zero => .one
  | .one => .two
  | .two => .three
  | .three => .four
  | .four => .zero
def plus (x : F) : F → F
  | .zero => x
  | .one => inc x
  | .two => inc (inc x)
  | .three => inc (inc (inc x))
  | .four => inc (inc (inc (inc x)))
def times (x : F) : F → F
  | .zero => .zero
  | .one => x
  | .two => plus x x
  | .three => plus x (plus x x)
  | .four => plus x (plus x (plus x x))

theorem associative (x y z : F) : plus (plus x y) z = plus x (plus y z) := by
  cases x <;> cases y <;> cases z <;> rfl

theorem group (x y z : F) : times (times x y) z = times x (times y z) := by
  cases x <;> cases y <;> cases z <;> rfl

theorem distribute (x y z : F) :
    times x (plus y z) = plus (times x y) (times x z) := by
  cases x <;> cases y <;> cases z <;> rfl

def field : Scalar F where
  zero := .zero
  one := .one
  add := plus
  mul := times
  empty x := by cases x <;> rfl
  commute x y := by cases x <;> cases y <;> rfl
  assoc := associative
  times x y := by cases x <;> cases y <;> rfl
  unit _ := rfl
  absorb _ := rfl
  group := group
  expand := distribute

theorem units : Units field := by
  intro x
  cases x with
  | zero => exact .inl rfl
  | one => exact .inr ⟨.one,rfl⟩
  | two => exact .inr ⟨.three,rfl⟩
  | three => exact .inr ⟨.two,rfl⟩
  | four => exact .inr ⟨.four,rfl⟩

def test := [F.zero,F.one,F.two]
def all := [F.zero,F.one,F.two,F.three,F.four]
def quadratic := [F.zero,F.four,F.one]
def fifth := [F.zero,F.four,F.zero,F.zero,F.zero,F.one]

theorem distinct : Distinct all :=
  ⟨⟨fun e => F.noConfusion e,fun e => F.noConfusion e,fun e => F.noConfusion e,
      fun e => F.noConfusion e,trivial⟩,
   ⟨fun e => F.noConfusion e,fun e => F.noConfusion e,fun e => F.noConfusion e,trivial⟩,
   ⟨fun e => F.noConfusion e,fun e => F.noConfusion e,trivial⟩,
   ⟨fun e => F.noConfusion e,trivial⟩,trivial,trivial⟩

theorem threePoints (a b c : F) (h : Roots field [a,b,c] test) :
    a=F.zero ∧ b=F.zero ∧ c=F.zero := by
  have d : Distinct test := ⟨⟨fun e => F.noConfusion e,fun e => F.noConfusion e,trivial⟩,
    ⟨fun e => F.noConfusion e,trivial⟩,trivial,trivial⟩
  have t := hit field units [a,b,c] test (Nat.le_refl _) d h
  exact ⟨t.1,t.2.1,t.2.2.1⟩

theorem five (cs : List F) (l : cs.length ≤ 5) (h : Roots field cs all) : Null field cs :=
  hit field units cs all l distinct h

theorem twoMiss : Roots field quadratic [F.zero,F.one] ∧ eval field F.two quadratic = F.two :=
  ⟨⟨rfl,rfl,trivial⟩,rfl⟩

theorem fifthMiss :
    Roots field fifth all ∧ (∀ x, eval field x fifth = F.zero) ∧ ¬Null field fifth :=
  ⟨⟨rfl,rfl,rfl,rfl,rfl,trivial⟩,by intro x; cases x <;> rfl,
    fun h => F.noConfusion (show F.four = F.zero from h.2.1)⟩

end NyeStack.FivePoints
