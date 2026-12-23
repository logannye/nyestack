import Receiver

/-! An optional dependent fragment. The calculus owns level checking, context
    extension and substitution. There is no synthetic, global type of all types. -/
namespace NyeStack.Kernel
universe u v

structure Binding (K : Kernel.{u,v}) where
  univ : Nat → K.Tm
  extend : K.Tm → K.Ctx → K.Ctx
  lam : K.Tm → K.Tm → K.Tm
  intro : ∀ g A B t i j, K.has g A (univ i) → K.has (extend A g) B (univ j) →
    K.has (extend A g) t B → K.has g (lam A t) (K.pi A B)
  cut : ∀ g A B t x, K.has (extend A g) t B → K.has g x A → K.has g (K.sub x t) (K.sub x B)

namespace Binding
variable {K : Kernel.{u,v}} (b : Binding K) {g : K.Ctx}

structure Question (b : Binding K) (g : K.Ctx) where
  target : K.Tm
  level : Nat
  formed : K.has g target (b.univ level)

def request (g : K.Ctx) (A : K.Tm) (i : Nat) : Option (b.Question g) :=
  (K.submit g (b.univ i) A).map fun a => ⟨a.val,i,a.property⟩

theorem request_iff (g : K.Ctx) (A : K.Tm) (i : Nat) :
    (b.request g A i).isSome = true ↔ K.has g A (b.univ i) := by
  rw [request, Option.isSome_map]
  exact submit_iff _ _ _

def answer (q : b.Question g) (c : K.Catalog g) (p : Recipe K) :
    Option (K.Solution g q.target) := p.solve c q.target

/-- Abstract an open answer. Only the dependent function is now closed over this input. -/
def discharge (a : b.Question g) (q : b.Question (b.extend a.target g))
    (t : K.Solution (b.extend a.target g) q.target) : K.Solution g (K.pi a.target q.target) :=
  ⟨b.lam a.target t.val,b.intro _ _ _ _ _ _ a.formed q.formed t.property⟩

def instantiate {A B} (t : K.Solution (b.extend A g) B) (x : K.Solution g A) :
    K.Solution g (K.sub x.val B) :=
  ⟨K.sub x.val t.val,b.cut _ _ _ _ _ t.property x.property⟩

/-- An explicit, checked incompatibility. It takes a receiver-specific
    contradiction law to turn this object into nonexistence. -/
theorem refute (q : b.Question g) {B : K.Tm} (r : K.Solution g (K.pi q.target B))
    (empty : ∀ x : K.Solution g q.target, K.Solution g (K.sub x.val B) → False) :
    ¬ Nonempty (K.Solution g q.target) :=
  fun ⟨x⟩ => empty x (Kernel.apply r x)
end Binding

structure Pairs {K : Kernel} (b : Binding K) where
  sigma : K.Tm → K.Tm → K.Tm
  pair : K.Tm → K.Tm → K.Tm → K.Tm → K.Tm
  fst : K.Tm → K.Tm
  snd : K.Tm → K.Tm
  intro : ∀ g A B x y i j, K.has g A (b.univ i) → K.has (b.extend A g) B (b.univ j) →
    K.has g x A → K.has g y (K.sub x B) → K.has g (pair A B x y) (sigma A B)
  split : ∀ g A B t, K.has g t (sigma A B) →
    K.has g (fst t) A ∧ K.has g (snd t) (K.sub (fst t) B)

namespace Pairs
variable {K : Kernel} {b : Binding K} (p : Pairs b) {g : K.Ctx}

def pack (a : b.Question g) (q : b.Question (b.extend a.target g))
    (x : K.Solution g a.target) (y : K.Solution g (K.sub x.val q.target)) :
    K.Solution g (p.sigma a.target q.target) :=
  ⟨p.pair _ _ x.val y.val,p.intro _ _ _ _ _ _ _ a.formed q.formed x.property y.property⟩

def unpack {A B} (t : K.Solution g (p.sigma A B)) :
    (x : K.Solution g A) × K.Solution g (K.sub x.val B) :=
  let ok := p.split _ _ _ _ t.property
  ⟨⟨p.fst t.val,ok.1⟩,⟨p.snd t.val,ok.2⟩⟩
end Pairs
end NyeStack.Kernel
