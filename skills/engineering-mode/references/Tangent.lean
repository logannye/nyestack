/-!
Tangent vectors as derivations on algebras of observables. The receiver
instantiates those operations and checks its smooth maps. The laws below
also apply to first jets. They do not assert analytic regularity.
-/
namespace NyeStack.Tangent
set_option genInjectivity false

structure Scalars where
  R : Type
  zero : R
  add : R → R → R
  mul : R → R → R

structure Space (K : Scalars) where
  Point : Type
  Obs : Type
  value : Point → Obs → K.R
  const : K.R → Obs
  add : Obs → Obs → Obs
  mul : Obs → Obs → Obs
  evalConst : ∀ p k, value p (const k) = k
  evalAdd : ∀ p a b, value p (add a b) = K.add (value p a) (value p b)
  evalMul : ∀ p a b, value p (mul a b) = K.mul (value p a) (value p b)

variable {K : Scalars}
structure Map (X Y : Space K) where
  run : X.Point → Y.Point
  pull : Y.Obs → X.Obs
  atPoint : ∀ p a, X.value p (pull a) = Y.value (run p) a
  constants : ∀ k, pull (Y.const k) = X.const k
  additive : ∀ a b, pull (Y.add a b) = X.add (pull a) (pull b)
  product : ∀ a b, pull (Y.mul a b) = X.mul (pull a) (pull b)

structure Vector (X : Space K) (p : X.Point) where
  act : X.Obs → K.R
  constant : ∀ k, act (X.const k) = K.zero
  additive : ∀ a b, act (X.add a b) = K.add (act a) (act b)
  linear : ∀ k b, act (X.mul (X.const k) b) = K.mul k (act b)
  leibniz : ∀ a b, act (X.mul a b) =
    K.add (K.mul (X.value p a) (act b)) (K.mul (act a) (X.value p b))

variable {X Y Z : Space K} {p : X.Point}

def push (f : Map X Y) (v : Vector X p) : Vector Y (f.run p) where
  act a := v.act (f.pull a)
  constant k := by rw [f.constants,v.constant]
  additive a b := by rw [f.additive,v.additive]
  linear k b := by rw [f.product,f.constants,v.linear]
  leibniz a b := by rw [f.product,v.leibniz,f.atPoint,f.atPoint]

def thenMap (f : Map X Y) (g : Map Y Z) : Map X Z where
  run x := g.run (f.run x)
  pull a := f.pull (g.pull a)
  atPoint x a := (f.atPoint x _).trans (g.atPoint _ a)
  constants k := by rw [g.constants,f.constants]
  additive a b := by rw [g.additive,f.additive]
  product a b := by rw [g.product,f.product]

theorem chain (f : Map X Y) (g : Map Y Z) (v : Vector X p) (a : Z.Obs) :
    (push g (push f v)).act a = (push (thenMap f g) v).act a := rfl

structure Coordinates (X Y : Space K) where
  out : Map X Y
  back : Map Y X
  source : ∀ x, back.run (out.run x) = x
  target : ∀ y, out.run (back.run y) = y
  left : ∀ a, out.pull (back.pull a) = a
  right : ∀ b, back.pull (out.pull b) = b

theorem inverse (chart : Coordinates X Y) (v : Vector X p) (a : X.Obs) :
    chart.back.run (chart.out.run p) = p ∧
    (push chart.back (push chart.out v)).act a = v.act a :=
  ⟨chart.source p,congrArg v.act (chart.left a)⟩

theorem preservesDirection (chart : Coordinates X Y) (v w : Vector X p)
    (e : ∀ b, (push chart.out v).act b = (push chart.out w).act b) (a : X.Obs) :
    v.act a = w.act a :=
  (inverse chart v a).2.symm.trans ((e (chart.back.pull a)).trans (inverse chart w a).2)

/-- Jets at the origin with value and two first-order coefficients. Products
    discard every quadratic term. The scalars in this example are naturals. -/
abbrev Jet := Nat × Nat × Nat

def base : Scalars := ⟨Nat,0,Nat.add,Nat.mul⟩
def jets : Space base where
  Point := Unit
  Obs := Jet
  value _ a := a.1
  const k := (k,0,0)
  add a b := (a.1+b.1,a.2.1+b.2.1,a.2.2+b.2.2)
  mul a b := (a.1*b.1,a.1*b.2.1+a.2.1*b.1,a.1*b.2.2+a.2.2*b.1)
  evalConst _ _ := rfl
  evalAdd _ _ _ := rfl
  evalMul _ _ _ := rfl

def dx : Vector jets () where
  act a := a.2.1
  constant _ := rfl
  additive _ _ := rfl
  linear k b := by
    change Nat at k
    change k * b.2.1 + 0*b.1 = k * b.2.1
    rw [Nat.zero_mul]
    rfl
  leibniz _ _ := rfl

def swap : Map jets jets where
  run := id
  pull a := (a.1,a.2.2,a.2.1)
  atPoint _ _ := rfl
  constants _ := rfl
  additive _ _ := rfl
  product _ _ := rfl

def chart : Coordinates jets jets :=
  ⟨swap,swap,fun _ => rfl,fun _ => rfl,fun _ => rfl,fun _ => rfl⟩

def squared (v : Vector jets ()) : Nat :=
  let a : Nat := v.act (0,1,0)
  let b : Nat := v.act (0,0,1)
  a*a + 2*(b*b)

theorem nontrivial (a : Jet) : (push chart.out dx).act a = a.2.2 := rfl

theorem metric :
    squared dx = 1 ∧ squared (push chart.out dx) = 2 ∧
    squared dx ≠ squared (push chart.out dx) :=
  ⟨rfl,rfl,by decide⟩

end NyeStack.Tangent
