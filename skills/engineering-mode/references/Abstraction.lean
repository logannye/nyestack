import FixedPoints

/-! A sound approximation can exclude an error. Inclusion alone cannot confirm it. -/
namespace NyeStack.Abstraction
set_option genInjectivity false
open NyeStack.FixedPoints
variable {X Y : Type}

structure Connection (X Y : Type) where
  alpha : Region X → Region Y
  gamma : Region Y → Region X
  adjoint : ∀ p q, Sub (alpha p) q ↔ Sub p (gamma q)

variable (c : Connection X Y)

theorem unitBound (p : Region X) : Sub p (c.gamma (c.alpha p)) :=
  (c.adjoint _ _).mp (fun _ h => h)

theorem counitBound (q : Region Y) : Sub (c.alpha (c.gamma q)) q :=
  (c.adjoint _ _).mpr (fun _ h => h)

theorem alphaMono : Mono c.alpha :=
  fun {_ q} s => (c.adjoint _ _).mpr (fun x h => unitBound c q x (s x h))

theorem gammaMono : Mono c.gamma :=
  fun {p _} s => (c.adjoint _ _).mp (fun y h => s y (counitBound c p y h))

def project (view : X → Y) : Connection X Y where
  alpha p y := ∃ x, p x ∧ view x = y
  gamma q x := q (view x)
  adjoint p q := by
    constructor
    · exact fun h x hx => h (view x) ⟨x,hx,rfl⟩
    · intro h y hy
      obtain ⟨x,hx,e⟩ := hy
      exact e ▸ h x hx

variable (f : Region X → Region X) (g : Region Y → Region Y)

def best (q : Region Y) := c.alpha (f (c.gamma q))
def Sound := ∀ q, Sub (f (c.gamma q)) (c.gamma (g q))

theorem optimal : Sound c f g ↔ ∀ q, Sub (best c f q) (g q) :=
  ⟨fun h q => (c.adjoint _ _).mpr (h q),fun h q => (c.adjoint _ _).mp (h q)⟩

theorem bestSound : Sound c f (best c f) :=
  fun _ => unitBound c _

theorem bestMono (m : Mono f) : Mono (best c f) :=
  fun h => alphaMono c (m (gammaMono c h))

theorem invariant (s : Sound c f g) (q : Region Y) (h : Sub (g q) q) :
    Sub (lfp f) (c.gamma q) :=
  induct f _ (fun x hx => gammaMono c h x (s q x hx))

theorem approximation (s : Sound c f g) (m : Mono g) :
    Sub (c.alpha (lfp f)) (lfp g) :=
  (c.adjoint _ _).mpr (invariant c f g s _ (leastClosed g m))

theorem exclude (s : Sound c f g) (q : Region Y) (h : Sub (g q) q)
    (x : X) (bad : ¬c.gamma q x) : ¬lfp f x :=
  fun reached => bad (invariant c f g s q h x reached)

/-- Reachable pairs always agree. Projecting away the second bit loses this invariant. -/
def agree : Region (Bool × Bool) := fun x => x.1 = x.2
def toggle (x : Bool × Bool) := (!x.1,!x.2)
def flow := step (fun x => x = (false,false)) (fun x y => y = toggle x)
def first : Connection (Bool × Bool) Bool := project Prod.fst

theorem lockstep : Sub (lfp flow) agree := by
  apply induct
  intro y h
  cases h with
  | inl a => cases a; rfl
  | inr b =>
    obtain ⟨x,hx,e⟩ := b
    cases e
    exact congrArg Bool.not hx

theorem spurious :
    first.gamma (lfp (best first flow)) (true,false) ∧ ¬lfp flow (true,false) := by
  have rule : Mono flow := stepMono _ _
  have start : lfp flow (false,false) := leastClosed flow rule _ (.inl rfl)
  have next : lfp flow (true,true) :=
    leastClosed flow rule _ (.inr ⟨_,start,rfl⟩)
  exact ⟨approximation first flow _ (bestSound first flow) (bestMono first flow rule)
    true ⟨_,next,rfl⟩,fun h => Bool.false_ne_true (lockstep _ h).symm⟩

end NyeStack.Abstraction
