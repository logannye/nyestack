import Capability
import Receiver

/-! Exact declaration identity, application certificates and safe extension of the receiver's catalog. -/
namespace NyeStack.Kernel
universe u v
variable {K : Kernel.{u,v}} {g : K.Ctx}

/-- Duplicate keys are rejected, including duplicates of an identical term. This is
    immutable registration, not a last-writer-wins map. -/
def extend (c : K.Catalog g) (k : Key) (d : K.Declaration g) : Option (K.Catalog g) :=
  match c k with
  | some _ => none
  | none => some fun j => if k = j then some d else c j

theorem fresh {c b : K.Catalog g} {k : Key} {d : K.Declaration g}
    (e : extend c k d = some b) :
    c k = none ∧ b k = some d ∧ ∀ j, k ≠ j → c j = b j := by
  unfold extend at e
  cases h : c k with
  | some a => rw [h] at e; cases e
  | none =>
    rw [h] at e
    cases e
    refine ⟨rfl,?_,?_⟩
    · simp only [↓reduceIte]
    · intro j ne
      simp only [ne, ↓reduceIte]

theorem Recipe.present {c : K.Catalog g} {p : Recipe K} {G t}
    (ok : Recipe.Derives c p G t) (k : Key) (reads : p.reads k) : ∃ d, c k = some d := by
  induction ok with
  | use h _ => cases reads; exact ⟨_,h⟩
  | call _ _ _ _ ih jh => exact Or.elim reads ih jh

/-- Extending a catalog preserves all *successful* recipes. Previously missing
    answers may become available. No assumption of negative preservation. -/
theorem preserved {c b : K.Catalog g} {k : Key} {d : K.Declaration g}
    (e : extend c k d = some b) {p : Recipe K} {G t}
    (ok : p.replay c G = some t) : p.replay b G = some t := by
  have step := fresh e
  refine (p.stable c b G ?_).symm.trans ok
  intro j reads
  apply step.2.2 j
  intro same
  obtain ⟨_,h⟩ := Recipe.present (Recipe.sound ok) j reads
  rw [← same,step.1] at h
  cases h

/-- A registry change can never silently retarget a typed answer. This export
    requires the original, externally supplied question and the exact returned term. -/
def application (c : K.Catalog g) : Spec where
  Input := K.Tm
  pre _ := True
  Out _ := K.Tm
  post goal t := K.has g t goal ∧ ∃ p, Recipe.Derives c p goal t

def matchesTerm [DecidableEq K.Tm] (c : K.Catalog g) (goal t : K.Tm) (p : Recipe K) : Bool :=
  decide (p.replay c goal = some t)

def checker [DecidableEq K.Tm] (c : K.Catalog g) : (application c).Checker where
  Witness _ _ := Recipe K
  test := matchesTerm c
  sound := by
    intro goal t p _ ok
    have h := Recipe.sound (c := c) (p := p) (G := goal) (t := t) (of_decide_eq_true ok)
    exact ⟨h.valid, p, h⟩

theorem application_iff [DecidableEq K.Tm] (c : K.Catalog g)
    (goal t : K.Tm) (p : Recipe K) :
    ((checker c).submit ⟨goal,True.intro⟩ t p).isSome = true ↔ Recipe.Derives c p goal t :=
  (Spec.Checker.exact (checker c) _ t p).trans
    ⟨fun h => Recipe.sound (of_decide_eq_true h), fun h => decide_eq_true (Recipe.complete h)⟩

/-- A successful submission only discharges this goal in this context. -/
def publish {c : K.Catalog g} {q : (application c).Request}
    (a : (application c).Answer q) : K.Declaration g := ⟨q.val, a.val, a.property.1⟩

/-- Exports can serve as typed rules with no premises. -/
def fact (d : K.Declaration g) : Rule K.Tm (K.Solution g) where
  Slot := Empty
  need := Empty.elim
  gives := d.target
  assemble _ := ⟨d.term,d.valid⟩

/-- Fix the argument first. Substituting the *same* term in the result type
    prevents workers from applying a function to a different witness. -/
def specialize {A : K.Tm} (B : K.Tm) (x : K.Solution g A) :
    Rule K.Tm (K.Solution g) where
  Slot := Unit
  need _ := K.pi A B
  gives := K.sub x.val B
  assemble h := apply (h ()) x

end NyeStack.Kernel

namespace NyeStack.Kernel
universe u v
variable {K : Kernel.{u,v}} {g : K.Ctx}

/-- The consumer fixes the goal, catalog and admitted references for this use.
    Revocation invalidates the old use even when term bytes have not changed. -/
structure Request (K : Kernel) (g : K.Ctx) where
  target : K.Tm
  source : K.Catalog g
  permit : Key → Bool

namespace Request

def view (q : K.Request g) : K.Catalog g :=
  fun k => if q.permit k then q.source k else none

def run (q : K.Request g) (p : Recipe K) : Option (K.Solution g q.target) :=
  p.solve q.view q.target

theorem authorized {q : K.Request g} {p : Recipe K} (ok : (q.run p).isSome = true)
    {k} (read : p.reads k) : q.permit k = true ∧ ∃ d, q.source k = some d := by
  obtain ⟨_,h⟩ := (Recipe.solve_iff _ _ _).mp ok
  obtain ⟨d,e⟩ := Recipe.present h k read
  unfold view at e
  split at e
  · exact ⟨‹_›,d,e⟩
  · cases e

theorem available {q : K.Request g} {p : Recipe K}
    (perm : ∀ k, p.reads k → q.permit k = true) :
    q.run p = p.solve q.source q.target := by
  have same := p.stable q.view q.source q.target (fun k r => by simp [view,perm k r])
  unfold run Recipe.solve
  split <;> split <;> simp_all

end Request
end NyeStack.Kernel
