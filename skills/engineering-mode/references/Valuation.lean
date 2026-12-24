/-!
The receiver provides its measurable sets, value equivalence and
countable summation relation. The pushforward construction uses only
preimages. No choice of a limit operator is made here.
-/
namespace NyeStack.Valuation
set_option genInjectivity false

abbrev Event (X : Type) := X → Prop
variable {X Y Z : Type}

def unionOf (f : Nat → Event X) : Event X := fun x => ∃ i, f i x
def Disjoint (f : Nat → Event X) := ∀ i j x, f i x → f j x → i = j

structure SigmaSets (X : Type) where
  has : Event X → Prop
  top : has (fun _ => True)
  ext : ∀ p q, (∀ x, p x ↔ q x) → has p → has q
  complement : ∀ p, has p → has (fun x => ¬p x)
  union : ∀ f, (∀ i, has (f i)) → has (unionOf f)

structure Values where
  R : Type
  eqv : R → R → Prop
  eqLaws : Equivalence eqv
  zero : R
  unit : R
  sum : (Nat → R) → R → Prop
  unique : ∀ f a b, sum f a → sum f b → eqv a b

variable {S : SigmaSets X} {T : SigmaSets Y} {U : SigmaSets Z} {V : Values}

structure Measure (S : SigmaSets X) (V : Values) where
  mass : Event X → V.R
  congr : ∀ p q, S.has p → S.has q → (∀ x, p x ↔ q x) → V.eqv (mass p) (mass q)
  empty : V.eqv (mass (fun _ => False)) V.zero
  countable : ∀ f, (∀ i, S.has (f i)) → Disjoint f →
    V.sum (fun i => mass (f i)) (mass (unionOf f))

def Normal (m : Measure S V) := V.eqv (m.mass (fun _ => True)) V.unit

structure Map (S : SigmaSets X) (T : SigmaSets Y) where
  run : X → Y
  measurable : ∀ p, T.has p → S.has (fun x => p (run x))

def thenMap (f : Map S T) (g : Map T U) : Map S U where
  run x := g.run (f.run x)
  measurable p h := f.measurable _ (g.measurable p h)

def push (f : Map S T) (m : Measure S V) : Measure T V where
  mass p := m.mass (fun x => p (f.run x))
  congr p q hp hq eq := m.congr _ _ (f.measurable p hp) (f.measurable q hq) (fun x => eq (f.run x))
  empty := m.empty
  countable a h d := m.countable (fun i x => a i (f.run x))
    (fun i => f.measurable _ (h i)) (fun i j x => d i j (f.run x))

theorem transport (f : Map S T) (m : Measure S V) (a : Nat → Event Y)
    (h : ∀ i, T.has (a i)) (d : Disjoint a) :
    V.sum (fun i => (push f m).mass (a i)) ((push f m).mass (unionOf a)) :=
  (push f m).countable a h d

theorem normalized (f : Map S T) (m : Measure S V) (h : Normal m) :
    Normal (push f m) := h

theorem composite (f : Map S T) (g : Map T U) (m : Measure S V) (p : Event Z) :
    (push g (push f m)).mass p = (push (thenMap f g) m).mass p := rfl

/-- The event of success itself represents a zero-or-one mass.
    Its disjoint sum means that exactly one summand can witness success. -/
def truth : Values where
  R := Prop
  eqv := Iff
  eqLaws := ⟨fun _ => Iff.rfl,Iff.symm,Iff.trans⟩
  zero := False
  unit := True
  sum f p := (p ↔ ∃ i, f i) ∧ (∀ i j, f i → f j → i = j)
  unique _ _ _ a b := a.1.trans b.1.symm

def point (S : SigmaSets X) (x : X) : Measure S truth where
  mass p := p x
  congr _ _ _ _ eq := eq x
  empty := Iff.rfl
  countable _ _ d := ⟨Iff.rfl,fun i j => d i j x⟩

theorem pointRule (f : Map S T) (x : X) (p : Event Y) :
    Normal (push f (point S x)) ∧ (push f (point S x)).mass p = (point T (f.run x)).mass p :=
  ⟨Iff.rfl,rfl⟩

theorem overlap :
    ¬ truth.sum (fun _ => True) True := fun h =>
  Nat.noConfusion (h.2 0 1 True.intro True.intro)

end NyeStack.Valuation
