/-!
The order is inclusion. Equality is agreement at every state. Theorems
do not require a decision procedure, enumeration or stabilization bound.
-/
namespace NyeStack.FixedPoints
set_option genInjectivity false

abbrev Region (X : Type) := X → Prop
variable {X Y : Type}
def Sub (p q : Region X) := ∀ x, p x → q x
def Same (p q : Region X) := ∀ x, p x ↔ q x

def meet (family : Region (Region X)) : Region X :=
  fun x => ∀ p, family p → p x
def join (family : Region (Region X)) : Region X :=
  fun x => ∃ p, family p ∧ p x

theorem lower (family : Region (Region X)) (q : Region X) :
    Sub q (meet family) ↔ ∀ p, family p → Sub q p :=
  ⟨fun h p hp x hx => h x hx p hp,fun h x hx p hp => h p hp x hx⟩

theorem upper (family : Region (Region X)) (q : Region X) :
    Sub (join family) q ↔ ∀ p, family p → Sub p q :=
  ⟨fun h p hp x hx => h x ⟨p,hp,hx⟩,fun h x ⟨p,hp,hx⟩ => h p hp x hx⟩

def Mono (f : Region X → Region Y) :=
  ∀ {p q}, Sub p q → Sub (f p) (f q)

variable (f : Region X → Region X)
def lfp := meet (fun p => Sub (f p) p)
def gfp := join (fun p => Sub p (f p))

theorem induct (p : Region X) (h : Sub (f p) p) : Sub (lfp f) p :=
  fun _ hx => hx p h

theorem coinduct (p : Region X) (h : Sub p (f p)) : Sub p (gfp f) :=
  fun _ hx => ⟨p,h,hx⟩

theorem leastClosed (m : Mono f) : Sub (f (lfp f)) (lfp f) :=
  fun x hx p h => h x (m (induct f p h) x hx)

theorem greatestSupported (m : Mono f) : Sub (gfp f) (f (gfp f)) :=
  fun x ⟨p,h,hx⟩ => m (coinduct f p h) x (h x hx)

theorem leastFixed (m : Mono f) : Same (lfp f) (f (lfp f)) :=
  fun x => ⟨induct f _ (m (leastClosed f m)) x,leastClosed f m x⟩

theorem greatestFixed (m : Mono f) : Same (gfp f) (f (gfp f)) :=
  fun x => ⟨greatestSupported f m x,coinduct f _ (m (greatestSupported f m)) x⟩

theorem compareLeast (g : Region X → Region X) (m : Mono g)
    (below : ∀ p, Sub (f p) (g p)) : Sub (lfp f) (lfp g) :=
  induct f _ (fun x hx => leastClosed g m x (below _ x hx))

def step (init : Region X) (edge : X → X → Prop) (p : Region X) : Region X :=
  fun y => init y ∨ ∃ x, p x ∧ edge x y

theorem stepMono (init : Region X) (edge : X → X → Prop) : Mono (step init edge) := by
  intro p q sub y h
  cases h with
  | inl a => exact .inl a
  | inr b =>
    obtain ⟨x,hx,e⟩ := b
    exact .inr ⟨x,sub x hx,e⟩

def loop := step (fun _ : Unit => False) (fun x y => x = y)

theorem unsupported : gfp loop () ∧ ¬ lfp loop () := by
  constructor
  · exact coinduct loop (fun _ => True) (fun y h => .inr ⟨y,h,rfl⟩) () True.intro
  · apply induct loop (fun _ => False) _ ()
    intro y h
    cases h with
    | inl h => exact h
    | inr h => exact h.elim (fun _ t => t.1)

end NyeStack.FixedPoints
