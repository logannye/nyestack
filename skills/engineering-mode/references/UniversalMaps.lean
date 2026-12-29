import FixedPoints

/-! Construct a least fixed point from arbitrary meets, and compare terminal objects
    by their mapping properties. Equality of predicates is kept pointwise. -/
namespace NyeStack.UniversalMaps
set_option genInjectivity false
universe u v

structure Meets (A : Type u) where
  le : A → A → Prop
  refl : ∀ x, le x x
  trans : ∀ {x y z}, le x y → le y z → le x z
  inf : (A → Prop) → A
  below : ∀ s x, le x (inf s) ↔ ∀ y, s y → le x y

variable {A : Type u} (p : Meets A) (f : A → A)
def candidate := p.inf (fun x => p.le (f x) x)

/-- No antisymmetry assumption is needed for the two inequalities. -/
theorem least (mono : ∀ {x y}, p.le x y → p.le (f x) (f y)) :
    p.le (candidate p f) (f (candidate p f)) ∧
    p.le (f (candidate p f)) (candidate p f) ∧
    ∀ x, p.le (f x) x → p.le (candidate p f) x := by
  let s := fun x => p.le (f x) x
  let a := candidate p f
  have lower : ∀ x, s x → p.le a x := (p.below s a).mp (p.refl a)
  have closed : p.le (f a) a := (p.below s _).mpr fun x h => p.trans (mono (lower x h)) h
  exact ⟨lower (f a) (mono closed), closed, lower⟩

theorem tarski (antisymm : ∀ x y, p.le x y → p.le y x → x = y)
    (mono : ∀ {x y}, p.le x y → p.le (f x) (f y)) :
    ∃ a, f a = a ∧ ∀ x, f x = x → p.le a x := by
  obtain ⟨h,k,minimal⟩ := least p f mono
  exact ⟨_,antisymm _ _ k h,fun x e => minimal x (e.symm ▸ p.refl x : p.le (f x) x)⟩

open FixedPoints

def predicates (X : Type) : Meets (Region X) where
  le := Sub
  refl _ _ h := h
  trans h k x a := k x (h x a)
  inf := meet
  below := lower

/-- The predicate instance computes the original library's least closure. -/
theorem recover {X : Type} (g : Region X → Region X) (m : Mono g) :
    Same (lfp g) (g (lfp g)) ∧ ∀ x, Sub (g x) x → Sub (lfp g) x := by
  obtain ⟨h,k,b⟩ := least (predicates X) g m
  exact ⟨fun x => ⟨h x,k x⟩,b⟩

theorem reversal : ¬∃ b : Bool, (!b) = b := by
  rintro ⟨b,h⟩
  cases b with
  | false => exact Bool.false_ne_true h.symm
  | true => exact Bool.false_ne_true h

/-- Only identity and composition are used. The construction therefore applies
    in every category, and even when the category laws have yet to be supplied. -/
structure Arrows (O : Type u) where
  Hom : O → O → Type v
  id : ∀ x, Hom x x
  comp : ∀ {x y z}, Hom x y → Hom y z → Hom x z

variable {O : Type u} (c : Arrows.{u,v} O)

structure Terminal (x : O) where
  arrive : ∀ a, c.Hom a x
  only : ∀ a (h : c.Hom a x), h = arrive a

def Inverse {x y : O} (h : c.Hom x y) (k : c.Hom y x) :=
  c.comp h k = c.id x ∧ c.comp k h = c.id y

theorem terminal {x y : O} (s : Terminal c x) (t : Terminal c y) :
    ∃ h : c.Hom x y, ∃ k : c.Hom y x, Inverse c h k ∧
      ∀ (g : c.Hom x y) (l : c.Hom y x), g = h ∧ l = k :=
  ⟨t.arrive x, s.arrive y,
    ⟨(s.only x _).trans (s.only x _).symm,(t.only y _).trans (t.only y _).symm⟩,
    fun g l => ⟨t.only x g,s.only y l⟩⟩

/-- Thin arrows recover mutual bounds between two greatest elements. -/
def thin (r : Meets A) : Arrows.{u,0} A where
  Hom a b := PLift (r.le a b)
  id a := ⟨r.refl a⟩
  comp f g := ⟨r.trans f.down g.down⟩

theorem greatest (x y : A) (s : ∀ a, p.le a x) (t : ∀ a, p.le a y) :
    p.le x y ∧ p.le y x := by
  have top (b : A) (k : ∀ a, p.le a b) : Terminal (thin p) b :=
    ⟨fun a => ⟨k a⟩,fun _ h => by cases h; rfl⟩
  obtain ⟨h,k,_⟩ := terminal (thin p) (top x s) (top y t)
  exact ⟨h.down,k.down⟩

/-- Nonempty incoming arrows alone do not ensure uniqueness. -/
def two : Arrows Unit where
  Hom _ _ := Bool
  id _ := true
  comp a b := a && b

theorem weak : (∀ a, Nonempty (two.Hom a ())) ∧ ¬Nonempty (Terminal two ()) := by
  refine ⟨fun _ => ⟨true⟩,?_⟩
  rintro ⟨t⟩
  exact Bool.false_ne_true ((t.only () false).trans (t.only () true).symm)

end NyeStack.UniversalMaps
