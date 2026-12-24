/-!
A category with an explicit equivalence on arrows. This supports pointwise
or observational equality without turning it into equality of source code.
Composition is written in execution order.
-/
namespace NyeStack.Universal
universe u v w
set_option genInjectivity false

structure Category where
  Obj : Type u
  Hom : Obj → Obj → Type v
  same : {a b : Obj} → Hom a b → Hom a b → Prop
  ident : (a : Obj) → Hom a a
  seq : {a b c : Obj} → Hom a b → Hom b c → Hom a c
  refl : ∀ {a b} (f : Hom a b), same f f
  sym : ∀ {a b} {f g : Hom a b}, same f g → same g f
  trans : ∀ {a b} {f g h : Hom a b}, same f g → same g h → same f h
  respects : ∀ {a b c} {f g : Hom a b} {h k : Hom b c},
    same f g → same h k → same (seq f h) (seq g k)
  left : ∀ {a b} (f : Hom a b), same (seq (ident a) f) f
  right : ∀ {a b} (f : Hom a b), same (seq f (ident b)) f
  assoc : ∀ {a b c d} (f : Hom a b) (g : Hom b c) (h : Hom c d),
    same (seq (seq f g) h) (seq f (seq g h))

variable {C : Category.{u,v}} {x y z : C.Obj}

structure Iso (C : Category.{u,v}) (a b : C.Obj) where
  to : C.Hom a b
  back : C.Hom b a
  out : C.same (C.seq to back) (C.ident a)
  home : C.same (C.seq back to) (C.ident b)

structure Product (C : Category.{u,v}) (x y : C.Obj) where
  obj : C.Obj
  first : C.Hom obj x
  second : C.Hom obj y
  pair : {t : C.Obj} → C.Hom t x → C.Hom t y → C.Hom t obj
  fst : ∀ {t} (a : C.Hom t x) (b : C.Hom t y), C.same (C.seq (pair a b) first) a
  snd : ∀ {t} (a : C.Hom t x) (b : C.Hom t y), C.same (C.seq (pair a b) second) b
  unique : ∀ {t} (a : C.Hom t x) (b : C.Hom t y) (m : C.Hom t obj),
    C.same (C.seq m first) a → C.same (C.seq m second) b → C.same m (pair a b)

theorem ext (p : Product C x y) (f g : C.Hom z p.obj)
    (l : C.same (C.seq f p.first) (C.seq g p.first))
    (r : C.same (C.seq f p.second) (C.seq g p.second)) : C.same f g :=
  C.trans (p.unique _ _ f l r) (C.sym (p.unique _ _ g (C.refl _) (C.refl _)))

theorem natural (p : Product C x y) {t : C.Obj}
    (e : C.Hom t z) (f : C.Hom z x) (g : C.Hom z y) :
    C.same (C.seq e (p.pair f g)) (p.pair (C.seq e f) (C.seq e g)) :=
  p.unique _ _ _
    (C.trans (C.assoc _ _ _) (C.respects (C.refl _) (p.fst _ _)))
    (C.trans (C.assoc _ _ _) (C.respects (C.refl _) (p.snd _ _)))

def compare (p q : Product C x y) : C.Hom p.obj q.obj := q.pair p.first p.second

theorem roundTrip (p q : Product C x y) :
    C.same (C.seq (compare p q) (compare q p)) (C.ident p.obj) := by
  apply ext p
  · exact C.trans (C.assoc _ _ _)
      (C.trans (C.respects (C.refl _) (p.fst _ _)) (C.trans (q.fst _ _) (C.sym (C.left _))))
  · exact C.trans (C.assoc _ _ _)
      (C.trans (C.respects (C.refl _) (p.snd _ _)) (C.trans (q.snd _ _) (C.sym (C.left _))))

def uniqueIso (p q : Product C x y) : Iso C p.obj q.obj :=
  ⟨compare p q,compare q p,roundTrip p q,roundTrip q p⟩

theorem uniqueMap (p q : Product C x y) (m : C.Hom p.obj q.obj)
    (l : C.same (C.seq m q.first) p.first) (r : C.same (C.seq m q.second) p.second) :
    C.same m (uniqueIso p q).to := q.unique _ _ _ l r

def types : Category.{w+1,w} where
  Obj := Type w
  Hom A B := A → B
  same f g := ∀ a, f a = g a
  ident _ := id
  seq f g := fun a => g (f a)
  refl _ _ := rfl
  sym h a := (h a).symm
  trans h k a := (h a).trans (k a)
  respects := fun {_ _ _ _ _ h _} e d a => (congrArg h (e a)).trans (d _)
  left _ _ := rfl
  right _ _ := rfl
  assoc _ _ _ _ := rfl

def cartesian (A B : Type w) : Product types A B where
  obj := A × B
  first := Prod.fst
  second := Prod.snd
  pair f g a := (f a,g a)
  fst _ _ _ := rfl
  snd _ _ _ := rfl
  unique _ _ _ h k a := Prod.ext (h a) (k a)

theorem twoChannels (A B : Type w) (u : A) (v : B) :
    (compare (cartesian A B) (cartesian A B)) (u,v) = (u,v) := rfl

/-- Forgetting a bit gives a cone with mediators for every pair, but
two different choices for an unobserved bit. -/
theorem notUniversal :
    (∀ (X : Type) (f g : X → Bool), ∃ h : X → (Bool × Bool) × Bool,
      (∀ x, (h x).1.1 = f x) ∧ ∀ x, (h x).1.2 = g x) ∧
    ¬(∀ a b : (Bool × Bool) × Bool, a.1.1 = b.1.1 → a.1.2 = b.1.2 → a = b) :=
  ⟨fun _ f g => ⟨fun x => ((f x,g x),true),fun _ => rfl,fun _ => rfl⟩,
    fun h => Bool.false_ne_true
      (congrArg Prod.snd (h ((false,false),false) ((false,false),true) rfl rfl))⟩

end NyeStack.Universal
