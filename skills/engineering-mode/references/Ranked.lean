/-! Theorems about finite ordered terms of arbitrary depth. No examples or
discovery traces enter the induction. An invariant can be strictly stronger
than the observation the receiver requests. -/
namespace NyeStack.Ranked
set_option genInjectivity false

structure Signature where
  Symbol : Type
  arity : Symbol → Nat

inductive Tree (S : Signature) where
  | node (f : S.Symbol) (children : Fin (S.arity f) → Tree S)

variable {S : Signature} {X Y Z D : Type}

abbrev Algebra (S : Signature) (X : Type) :=
  (f : S.Symbol) → (Fin (S.arity f) → X) → X

def fold (a : Algebra S X) : Tree S → X
  | .node f xs => a f (fun i => fold a (xs i))

def Closed (a : Algebra S X) (b : Algebra S Y) (rel : X → Y → Prop) : Prop :=
  ∀ (f : S.Symbol) (xs : Fin (S.arity f) → X) (ys : Fin (S.arity f) → Y),
    (∀ i, rel (xs i) (ys i)) → rel (a f xs) (b f ys)

def Agrees (a : Algebra S X) (b : Algebra S Y) (p : X → Z) (q : Y → Z) :=
  ∀ t : Tree S, p (fold a t) = q (fold b t)

theorem inductiveLift (a : Algebra S X) (b : Algebra S Y) (rel : X → Y → Prop)
    (closed : Closed a b rel) (t : Tree S) : rel (fold a t) (fold b t) := by
  induction t with
  | node f children ih => exact closed f _ _ ih

theorem transport (a : Algebra S X) (b : Algebra S Y) (rel : X → Y → Prop)
    (p : X → Z) (q : Y → Z) (closed : Closed a b rel)
    (recover : ∀ x y, rel x y → p x = q y) : Agrees a b p q :=
  fun t => recover _ _ (inductiveLift a b rel closed t)

theorem chain {a : Algebra S X} {b : Algebra S Y} {d : Algebra S D}
    {p : X → Z} {q : Y → Z} {r : D → Z} (left : Agrees a b p q)
    (right : Agrees b d q r) : Agrees a d p r := fun t => (left t).trans (right t)

theorem weaken {a : Algebra S X} {b : Algebra S Y} {p : X → Z} {q : Y → Z}
    (h : Agrees a b p q) (read : Z → D) :
    Agrees a b (fun x => read (p x)) (fun y => read (q y)) :=
  fun t => congrArg read (h t)

/-- An actual disagreement is a negative answer at this exact pair of readouts. -/
theorem refute {a : Algebra S X} {b : Algebra S Y} {p : X → Z} {q : Y → Z}
    (t : Tree S) (bad : p (fold a t) ≠ q (fold b t)) : ¬ Agrees a b p q :=
  fun h => bad (h t)

/-- This different obstruction only concerns the proposed representation.
Both terms must be realizable. No enumeration of all reachable values is assumed. -/
def Factors (summary : Tree S → X) (required : Tree S → Y) :=
  ∃ decode : X → Y, ∀ t, decode (summary t) = required t

theorem collision {summary : Tree S → X} {required : Tree S → Y}
    (x y : Tree S) (same : summary x = summary y) (separate : required x ≠ required y) :
    ¬ Factors summary required := by
  rintro ⟨decode,ok⟩
  exact separate (((ok x).symm.trans (congrArg decode same)).trans (ok y))

/-- Pairs of invariants may depend on one another during the induction.
Saving only the requested coordinate can therefore break a sound argument. -/
theorem simultaneous (a : Algebra S X) (b : Algebra S Y)
    (R T : X → Y → Prop)
    (first : ∀ (f : S.Symbol) (xs : Fin (S.arity f) → X) (ys : Fin (S.arity f) → Y),
      (∀ i, R (xs i) (ys i) ∧ T (xs i) (ys i)) → R (a f xs) (b f ys))
    (second : ∀ (f : S.Symbol) (xs : Fin (S.arity f) → X) (ys : Fin (S.arity f) → Y),
      (∀ i, R (xs i) (ys i) ∧ T (xs i) (ys i)) → T (a f xs) (b f ys))
    (t : Tree S) : R (fold a t) (fold b t) ∧ T (fold a t) (fold b t) :=
  inductiveLift a b (fun x y => R x y ∧ T x y)
    (fun f xs ys h => ⟨first f xs ys h,second f xs ys h⟩) t

/-- If every child respects a proposed relation, a failed root supplies
a failed closure case. A closure failure outside the image need not refute a tree. -/
theorem localObstruction {a : Algebra S X} {b : Algebra S Y} {R : X → Y → Prop}
    (f : S.Symbol) (xs : Fin (S.arity f) → Tree S)
    (smaller : ∀ i, R (fold a (xs i)) (fold b (xs i)))
    (failure : ¬ R (fold a (.node f xs)) (fold b (.node f xs))) :
    ¬ Closed a b R := fun closed => failure (closed f _ _ smaller)

end NyeStack.Ranked
