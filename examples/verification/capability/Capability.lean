/-! Typed contracts for a single receiver. A specification can exist without a solver.
    Proofs and checked witnesses carry their own hypotheses. -/
namespace NyeStack
universe u v w z i j k l

structure Spec where
  Input : Type u
  pre : Input → Prop
  Out : Input → Type v
  post : (x : Input) → Out x → Prop

namespace Spec
variable {S : Spec.{u,v}} {T : Spec.{w,z}} {U : Spec.{i,j}} {V : Spec.{k,l}}

abbrev Request (S : Spec) := {x : S.Input // S.pre x}
abbrev Answer (S : Spec) (x : S.Request) := {y : S.Out x.val // S.post x.val y}
abbrev Method (S : Spec) := (x : S.Request) → S.Answer x

/-- A search may abstain. Completeness is a different contract. -/
abbrev Search (S : Spec) := (x : S.Request) → Option (S.Answer x)

structure Checker (S : Spec.{u,v}) where
  Witness : (x : S.Input) → S.Out x → Type w
  test : (x : S.Input) → (y : S.Out x) → Witness x y → Bool
  sound : ∀ x y b, S.pre x → test x y b = true → S.post x y

def Checker.submit (c : S.Checker) (x : S.Request) (y : S.Out x.val)
    (b : c.Witness x.val y) : Option (S.Answer x) :=
  if h : c.test x.val y b = true then some ⟨y, c.sound _ _ _ x.property h⟩ else none

theorem Checker.exact (c : S.Checker) (x : S.Request) (y : S.Out x.val)
    (b : c.Witness x.val y) :
    (c.submit x y b).isSome = true ↔ c.test x.val y b = true := by
  unfold submit
  split
  · exact ⟨fun _ => ‹_›, fun _ => rfl⟩
  · rename_i h
    exact ⟨fun e => (by cases e), fun e => (h e).elim⟩

/-- T commissions an S problem. Recovery may use both the T request and its S answer. -/
structure Reduction (S : Spec.{u,v}) (T : Spec.{w,z}) where
  ask : T.Request → S.Request
  recover : (x : T.Request) → S.Answer (ask x) → T.Answer x

namespace Reduction

def run (r : Reduction S T) (m : S.Method) : T.Method := fun x => r.recover x (m (r.ask x))

def attempt (r : Reduction S T) (m : S.Search) : T.Search :=
  fun x => (m (r.ask x)).map (r.recover x)

def identity (S : Spec) : Reduction S S := ⟨id, fun _ a => a⟩

def thenDo (r : Reduction S T) (s : Reduction T U) : Reduction S U where
  ask x := r.ask (s.ask x)
  recover x a := s.recover x (r.recover (s.ask x) a)

theorem left (r : Reduction S T) : (identity S).thenDo r = r := rfl
theorem right (r : Reduction S T) : r.thenDo (identity T) = r := rfl
theorem assoc (r : Reduction S T) (s : Reduction T U) (t : Reduction U V) :
    (r.thenDo s).thenDo t = r.thenDo (s.thenDo t) := rfl

theorem run_compose (r : Reduction S T) (s : Reduction T U) (m : S.Method) :
    (r.thenDo s).run m = s.run (r.run m) := rfl

theorem search_compose (r : Reduction S T) (s : Reduction T U) (m : S.Search)
    (x : U.Request) : (r.thenDo s).attempt m x = s.attempt (r.attempt m) x := by
  change (m (r.ask (s.ask x))).map _ = ((m (r.ask (s.ask x))).map _).map _
  cases m (r.ask (s.ask x)) <;> rfl

/-- The valid contrapositive. A failed source search does not refute the destination. -/
theorem impossible (r : Reduction S T) (x : T.Request) (h : T.Answer x → False) :
    S.Answer (r.ask x) → False := fun y => h (r.recover x y)
end Reduction

/-- The second obligation may depend on the exact witness returned by the first. -/
structure Join (S : Spec.{u,v}) (T : Spec.{w,z}) (U : Spec.{i,j}) where
  first : U.Request → S.Request
  second : (x : U.Request) → S.Answer (first x) → T.Request
  finish : (x : U.Request) → (a : S.Answer (first x)) → T.Answer (second x a) → U.Answer x

def Join.run (r : Join S T U) (m : S.Method) (n : T.Method) : U.Method := fun x =>
  let a := m (r.first x)
  r.finish x a (n (r.second x a))

def Join.attempt (r : Join S T U) (m : S.Search) (n : T.Search) : U.Search := fun x =>
  (m (r.first x)).bind fun a => (n (r.second x a)).map (r.finish x a)

/-- A pending join is still parameterized by its exact missing premise. -/
def Join.residual (r : Join S T U) (x : U.Request) (a : S.Answer (r.first x)) :
    T.Answer (r.second x a) → U.Answer x := r.finish x a

end Spec

/-- A checked rule with arbitrary premise types. Hypotheses remain explicit. -/
structure Rule (J : Type u) (Evidence : J → Type v) where
  Slot : Type w
  need : Slot → J
  gives : J
  assemble : ((i : Slot) → Evidence (need i)) → Evidence gives

namespace Rule
variable {J : Type u} {E : J → Type v}

/-- Plug each port with a provider sharing its exact target. Dependent pairs name the residual ports. -/
def plug (r : Rule.{u,v,w} J E) (f : r.Slot → Rule.{u,v,z} J E)
    (align : ∀ i, (f i).gives = r.need i) : Rule J E where
  Slot := (i : r.Slot) × (f i).Slot
  need p := (f p.1).need p.2
  gives := r.gives
  assemble h := r.assemble fun i => (align i) ▸ (f i).assemble (fun j => h ⟨i,j⟩)

/-- Precompose with a family of verifiers, leaving the original implementation unrestricted. -/
def checked (r : Rule J E) (p : (j : J) → E j → Prop)
    (ok : ∀ h, (∀ i, p (r.need i) (h i)) → p r.gives (r.assemble h)) :
    Rule J (fun j => {x : E j // p j x}) where
  Slot := r.Slot
  need := r.need
  gives := r.gives
  assemble h := ⟨r.assemble (fun i => (h i).val), ok _ (fun i => (h i).property)⟩

end Rule
end NyeStack
