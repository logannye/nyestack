import Universal
import Capability

/-!
An operational category of the original capability reductions. Equality
observes every partial source method, including unanswered requests.
It deliberately forgets the implementation of a reduction and its cost.
-/
namespace NyeStack.CapabilityProduct
open Universal Spec
set_option genInjectivity false

abbrev Task := Spec.{0,0}
variable {A B C : Task}

def equivalent (f g : Reduction A B) :=
  ∀ (m : A.Search) (q : B.Request), f.attempt m q = g.attempt m q

theorem compatible {f g : Reduction A B} {h k : Reduction B C}
    (l : equivalent f g) (r : equivalent h k) : equivalent (f.thenDo h) (g.thenDo k) := by
  intro m q
  rw [Reduction.search_compose,Reduction.search_compose,r]
  exact congrArg (Option.map (k.recover q)) (l m (k.ask q))

def reductions : Category where
  Obj := Task
  Hom := Reduction
  same := equivalent
  ident := Reduction.identity
  seq := Reduction.thenDo
  refl _ _ _ := rfl
  sym h m q := (h m q).symm
  trans h k m q := (h m q).trans (k m q)
  respects := compatible
  left _ _ _ := rfl
  right _ _ _ := rfl
  assoc _ _ _ _ _ := rfl

def result (A B : Task) : A.Request ⊕ B.Request → Type
  | .inl q => A.Answer q
  | .inr q => B.Answer q

def choice (A B : Task) : Task where
  Input := A.Request ⊕ B.Request
  pre _ := True
  Out := result A B
  post _ _ := True

def left (A B : Task) : Reduction (choice A B) A where
  ask x := ⟨.inl x,trivial⟩
  recover _ r := r.val

def right (A B : Task) : Reduction (choice A B) B where
  ask y := ⟨.inr y,trivial⟩
  recover _ r := r.val

def route (f : Reduction C A) (g : Reduction C B) :
    (choice A B).Request → C.Request
  | ⟨.inl x,_⟩ => f.ask x
  | ⟨.inr y,_⟩ => g.ask y

def mediate (f : Reduction C A) (g : Reduction C B) : Reduction C (choice A B) where
  ask := route f g
  recover
    | ⟨.inl x,_⟩, a => ⟨f.recover x a,trivial⟩
    | ⟨.inr y,_⟩, b => ⟨g.recover y b,trivial⟩

theorem leftLaw (f : Reduction C A) (g : Reduction C B) :
    equivalent ((mediate f g).thenDo (left A B)) f := fun _ _ => rfl

theorem rightLaw (f : Reduction C A) (g : Reduction C B) :
    equivalent ((mediate f g).thenDo (right A B)) g := fun _ _ => rfl

theorem forget {X : Type} {p : X → Prop} (a b : Option (Subtype p))
    (h : a.map Subtype.val = b.map Subtype.val) : a = b := by
  cases a with
  | none => cases b <;> first | rfl | cases h
  | some x =>
    cases b with
    | none => cases h
    | some y =>
      obtain ⟨i,u⟩ := x
      obtain ⟨j,v⟩ := y
      have e : i = j := Option.some.inj h
      cases e
      rfl

theorem uniqueness (f : Reduction C A) (g : Reduction C B)
    (u : Reduction C (choice A B))
    (l : equivalent (u.thenDo (left A B)) f)
    (r : equivalent (u.thenDo (right A B)) g) :
    equivalent u (mediate f g) := by
  intro m q
  obtain ⟨q,v⟩ := q
  cases q with
  | inl x =>
    have a := (l m x).trans (leftLaw f g m x).symm
    rw [Reduction.search_compose,Reduction.search_compose] at a
    exact forget _ _ a
  | inr y =>
    have a := (r m y).trans (rightLaw f g m y).symm
    rw [Reduction.search_compose,Reduction.search_compose] at a
    exact forget _ _ a

def routing (A B : Task) : Product reductions A B where
  obj := choice A B
  first := left A B
  second := right A B
  pair := mediate
  fst := leftLaw
  snd := rightLaw
  unique := uniqueness

theorem replace (A B : Task) (other : Product reductions A B)
    (m : (choice A B).Search) (x : (choice A B).Request) :
    (((uniqueIso (routing A B) other).to.thenDo
      (uniqueIso (routing A B) other).back).attempt m x) = m x := by
  have h := (uniqueIso (routing A B) other).out m x
  exact h.trans (show (Reduction.identity (choice A B)).attempt m x = m x by
    change (m x).map id = m x
    cases m x <;> rfl)

end NyeStack.CapabilityProduct
