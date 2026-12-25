/-! Replay in a receiver-selected calculus. A proof-producing submission needs no trusted solver.
    An import must preserve the actual judgment, even for open terms. -/
-- Exhaustive case splits keep generated matchers independent of choice.
set_option backward.match.sparseCases false

namespace NyeStack
universe u v u' v' u'' v''

structure Kernel where
  Ctx : Type u
  Tm : Type v
  has : Ctx → Tm → Tm → Prop
  check : Ctx → Tm → Tm → Bool
  decides : ∀ g t A, check g t A = true ↔ has g t A
  pi : Tm → Tm → Tm
  app : Tm → Tm → Tm
  sub : Tm → Tm → Tm
  applyLaw : ∀ g f x A B, has g f (pi A B) → has g x A → has g (app f x) (sub x B)

namespace Kernel
variable {K : Kernel.{u,v}} {L : Kernel.{u',v'}} {M : Kernel.{u'',v''}}

/-- The context is a type index. To cross it, supply a checked interpretation. -/
structure Declaration (K : Kernel) (g : K.Ctx) where
  target : K.Tm
  term : K.Tm
  valid : K.has g term target

abbrev Solution (K : Kernel) (g : K.Ctx) (A : K.Tm) := {t : K.Tm // K.has g t A}

def submit (K : Kernel) (g : K.Ctx) (A t : K.Tm) : Option (K.Solution g A) :=
  if h : K.check g t A = true then some ⟨t,(K.decides _ _ _).mp h⟩ else none

theorem submit_iff (g : K.Ctx) (A t : K.Tm) :
    (K.submit g A t).isSome = true ↔ K.has g t A := by
  unfold submit
  split
  · rename_i h
    exact ⟨fun _ => (K.decides _ _ _).mp h, fun _ => rfl⟩
  · rename_i h
    exact ⟨fun e => (by cases e), fun a => (h ((K.decides _ _ _).mpr a)).elim⟩

def declare {g : K.Ctx} {A : K.Tm} (a : K.Solution g A) : K.Declaration g :=
  ⟨A, a.val, a.property⟩

def apply {g : K.Ctx} {A B : K.Tm} (f : K.Solution g (K.pi A B)) (x : K.Solution g A) :
    K.Solution g (K.sub x.val B) :=
  ⟨K.app f.val x.val, K.applyLaw _ _ _ _ _ f.property x.property⟩

structure Transport (K : Kernel.{u,v}) (L : Kernel.{u',v'}) where
  env : K.Ctx → L.Ctx
  map : K.Ctx → K.Tm → L.Tm
  preserves : ∀ g t A, K.has g t A → L.has (env g) (map g t) (map g A)

namespace Transport
def move (r : Transport K L) {g : K.Ctx} (d : K.Declaration g) : L.Declaration (r.env g) :=
  ⟨r.map g d.target, r.map g d.term, r.preserves _ _ _ d.valid⟩

def compose (r : Transport K L) (s : Transport L M) : Transport K M where
  env g := s.env (r.env g)
  map g t := s.map (r.env g) (r.map g t)
  preserves _ _ _ h := s.preserves _ _ _ (r.preserves _ _ _ h)

theorem move_compose (r : Transport K L) (s : Transport L M) {g} (d : K.Declaration g) :
    (r.compose s).move d = s.move (r.move d) := rfl

/-- Reflection is deliberately a separate premise. -/
theorem noAnswer (r : Transport K L) (g : K.Ctx) (A : K.Tm)
    (reflect : (∃ y, L.has (r.env g) y (r.map g A)) → ∃ x, K.has g x A)
    (absent : ¬ ∃ x, K.has g x A) : ¬ ∃ y, L.has (r.env g) y (r.map g A) :=
  fun h => absent (reflect h)
end Transport

/-- The receiver owns the whole key space, including revision. A look-up never accepts
    terms supplied by the submitting recipe. A catalog is local to one context. -/
structure Key where
  library : Nat
  revision : Nat
  slot : Nat
  deriving DecidableEq

abbrev Catalog (K : Kernel) (g : K.Ctx) := Key → Option (K.Declaration g)

inductive Recipe (K : Kernel) where
  | use (key : Key)
  | call (domain body : K.Tm) (fn arg : Recipe K)

namespace Recipe
variable {g : K.Ctx}

def reads (p : Recipe K) (k : Key) : Prop :=
  match p with
  | .use n => n = k
  | .call _ _ f x => f.reads k ∨ x.reads k

/-- At a leaf the consumer can request a convertible type. At a call the consumer
    checks the result type independently of the caller's suggested binder. -/
def replay (c : K.Catalog g) (p : Recipe K) (goal : K.Tm) : Option K.Tm :=
  match p with
  | .use k =>
    match c k with
    | none => none
    | some d => if K.check g d.term goal then some d.term else none
  | .call A B f x =>
    match replay c f (K.pi A B), replay c x A with
    | some s, some t => if K.check g (K.app s t) goal then some (K.app s t) else none
    | _, _ => none

/-- Declarative reconstruction, independent of the executable check function. -/
inductive Derives (c : K.Catalog g) : Recipe K → K.Tm → K.Tm → Prop where
  | use {k d G} : c k = some d → K.has g d.term G → Derives c (.use k) G d.term
  | call {f x A B s t G} :
      Derives c f (K.pi A B) s → Derives c x A t →
      K.has g (K.app s t) (K.sub t B) → K.has g (K.app s t) G →
      Derives c (.call A B f x) G (K.app s t)

theorem Derives.valid {c : K.Catalog g} {p A t} (h : Derives c p A t) : K.has g t A := by
  cases h with
  | use _ e => exact e
  | call _ _ _ e => exact e

theorem sound {c : K.Catalog g} {p : Recipe K} {G t} (h : replay c p G = some t) :
    Derives c p G t := by
  induction p generalizing G t with
  | use k =>
    rw [replay] at h
    cases e : c k with
    | none => rw [e] at h; cases h
    | some d =>
      rw [e] at h
      change (if K.check g d.term G then some d.term else none) = some t at h
      split at h
      · rename_i ok
        cases h
        exact .use e ((K.decides _ _ _).mp ok)
      · cases h
  | call A B f x ih jh =>
    rw [replay] at h
    cases a : replay c f (K.pi A B) with
    | none => rw [a] at h; cases h
    | some s =>
      cases b : replay c x A with
      | none => rw [a,b] at h; cases h
      | some u =>
        rw [a,b] at h
        change (if K.check g (K.app s u) G then some (K.app s u) else none) = some t at h
        split at h
        · rename_i ok
          cases h
          exact .call (ih a) (jh b) (K.applyLaw _ _ _ _ _ (ih a).valid (jh b).valid)
            ((K.decides _ _ _).mp ok)
        · cases h

theorem complete {c : K.Catalog g} {p G t} (h : Derives c p G t) : replay c p G = some t := by
  induction h with
  | use e ok => simp only [replay, e, (K.decides _ _ _).mpr ok, ↓reduceIte]
  | call _ _ _ ok ih jh =>
    simp only [replay, ih, jh, (K.decides _ _ _).mpr ok, ↓reduceIte]

theorem exact {c : K.Catalog g} {p : Recipe K} {G t} :
    replay c p G = some t ↔ Derives c p G t := ⟨sound,complete⟩

theorem stable (p : Recipe K) (c d : K.Catalog g) (G : K.Tm)
    (same : ∀ k, p.reads k → c k = d k) : replay c p G = replay d p G := by
  induction p generalizing G with
  | use k => rw [replay,replay,same k rfl]
  | call A B f x ih jh =>
    rw [replay,replay,ih _ (fun k h => same k (.inl h)),jh _ (fun k h => same k (.inr h))]

/-- A successful check becomes an answer to exactly G. The caller can re-export
    this through declare. None leaves the question open. -/
def solve (c : K.Catalog g) (p : Recipe K) (G : K.Tm) : Option (K.Solution g G) :=
  match h : replay c p G with
  | none => none
  | some t => some ⟨t,(sound h).valid⟩

theorem solve_iff (c : K.Catalog g) (p : Recipe K) (G : K.Tm) :
    (solve c p G).isSome = true ↔ ∃ t, Derives c p G t := by
  unfold solve
  split
  · rename_i h
    exact ⟨fun e => (by cases e), fun ⟨_,a⟩ => by rw [complete a] at h; cases h⟩
  · rename_i t h
    exact ⟨fun _ => ⟨t,sound h⟩, fun _ => rfl⟩
end Recipe
end Kernel
end NyeStack
