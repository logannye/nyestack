import Ranked

/-!
A common finite representation can be discovered by any search procedure.
To use it on unbounded terms we still owe constructor laws for every symbol
and every tuple of representatives, together with the receiver's observation.
-/
namespace NyeStack.Images
open Ranked
set_option genInjectivity false

variable {S : Signature} {K X Y Z O : Type}

def Respects (a : Algebra S X) :=
  ∀ (f : S.Symbol) (x y : Fin (S.arity f) → X), (∀ i, x i = y i) → a f x = a f y

def Commutes (a : Algebra S K) (b : Algebra S X) (p : K → X) :=
  ∀ (f : S.Symbol) (x : Fin (S.arity f) → K), p (a f x) = b f (fun i => p (x i))

structure Map (a : Algebra S K) (b : Algebra S X) where
  project : K → X
  compatible : Commutes a b project
  target : Respects b

variable {a : Algebra S K} {b : Algebra S X} {c : Algebra S Y} {d : Algebra S Z}

theorem decode (m : Map a b) (t : Tree S) :
    m.project (fold a t) = fold b t := by
  induction t with
  | node f xs ih =>
    exact (m.compatible f (fun i => fold a (xs i))).trans (m.target f _ _ ih)

def chain (u : Map a b) (v : Map b c) : Map a c where
  project x := v.project (u.project x)
  compatible f x :=
    (congrArg v.project (u.compatible f x)).trans (v.compatible f (fun i => u.project (x i)))
  target := v.target

theorem composed (u : Map a b) (v : Map b c) (t : Tree S) :
    v.project (u.project (fold a t)) = fold c t := decode (chain u v) t

theorem reassociate (u : Map a b) (v : Map b c) (w : Map c d) (x : K) :
    (chain (chain u v) w).project x = (chain u (chain v w)).project x := rfl

theorem agree (u : Map a b) (v : Map a c) (p : X → O) (q : Y → O)
    (same : ∀ k, p (u.project k) = q (v.project k)) : Agrees b c p q := by
  intro t
  exact (congrArg p (decode u t)).symm.trans
    ((same (fold a t)).trans (congrArg q (decode v t)))

/-- Coverage is needed for the converse on all rows of a proposed representation. -/
theorem recover (u : Map a b) (v : Map a c) (p : X → O) (q : Y → O)
    (covers : ∀ k, ∃ t, fold a t = k) (ok : Agrees b c p q) :
    ∀ k, p (u.project k) = q (v.project k) := by
  intro k
  obtain ⟨t,rfl⟩ := covers k
  exact (congrArg p (decode u t)).trans
    ((ok t).trans (congrArg q (decode v t)).symm)

/-- Discovery can retain a family of observations instead of the full state.
Each law names the child positions and observations it actually needs. -/
def Local {J : Type} {V : J → Type} (b : Algebra S X) (c : Algebra S Y)
    (p : (j : J) → X → V j) (q : (j : J) → Y → V j)
    (edges : (f : S.Symbol) → J → Fin (S.arity f) → J → Prop) :=
  ∀ (f : S.Symbol) (j : J) (x : Fin (S.arity f) → X) (y : Fin (S.arity f) → Y),
    (∀ i k, edges f j i k → p k (x i) = q k (y i)) → p j (b f x) = q j (c f y)

theorem family {J : Type} {V : J → Type}
    (p : (j : J) → X → V j) (q : (j : J) → Y → V j)
    (edges : (f : S.Symbol) → J → Fin (S.arity f) → J → Prop) (localLaw : Local b c p q edges)
    (j : J) : Agrees b c (p j) (q j) := by
  intro t
  induction t generalizing j with
  | node f xs ih => exact localLaw f j _ _ (fun i k _ => ih i k)

/-- A contextual split invalidates the proposed observation as a predictor.
It says nothing by itself about agreement between the two systems. -/
theorem split (b : Algebra S X) (p : X → O) (context : Tree S → Tree S)
    (x y : Tree S) (same : p (fold b x) = p (fold b y))
    (diff : p (fold b (context x)) ≠ p (fold b (context y))) :
    ¬Factors (fun t => p (fold b t)) (fun t => p (fold b (context t))) :=
  collision x y same diff

end NyeStack.Images
