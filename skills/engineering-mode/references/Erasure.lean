/-!
A proof of the exact dependency closure of a declared cut. The graph
can contain cycles. Each new affected version must be justified by an
earlier one. Closure alone would admit ungrounded components.
-/
namespace NyeStack.Erasure
set_option genInjectivity false
abbrev Edge := Nat × Nat

inductive Affected (roots : List Nat) (edges : List Edge) : Nat → Prop
  | initial {v : Nat} : v ∈ roots → Affected roots edges v
  | through {u v : Nat} : Affected roots edges u → (u,v) ∈ edges → Affected roots edges v

def Closed (P : Nat → Prop) (edges : List Edge) :=
  ∀ e ∈ edges, P e.1 → P e.2

theorem least {rs : List Nat} {es : List Edge} (P : Nat → Prop)
    (roots : ∀ v ∈ rs, P v) (closed : Closed P es) {v : Nat} (a : Affected rs es v) : P v := by
  induction a with
  | initial m => exact roots _ m
  | through _ m ih => exact closed _ m ih

def has (x : Nat) : List Nat → Bool
  | [] => false
  | a :: as => if x = a then true else has x as

def link (x : Edge) : List Edge → Bool
  | [] => false
  | a :: as => if x.1 = a.1 ∧ x.2 = a.2 then true else link x as

theorem found (x : Nat) (xs : List Nat) : has x xs = true ↔ x ∈ xs := by
  induction xs with
  | nil => exact ⟨(fun h => nomatch h), fun h => nomatch h⟩
  | cons a as ih =>
    rw [has]
    split
    · next e =>
      cases e
      exact ⟨fun _ => .head _,fun _ => rfl⟩
    · next ne =>
      constructor
      · exact fun h => .tail _ (ih.mp h)
      · intro m
        cases m with
        | head => exact False.elim (ne rfl)
        | tail _ h => exact ih.mpr h

theorem edge (x : Edge) (xs : List Edge) (h : link x xs = true) : x ∈ xs := by
  induction xs with
  | nil => cases h
  | cons a as ih =>
    rw [link] at h
    split at h
    · next e =>
      rcases x with ⟨x,y⟩
      rcases a with ⟨a,b⟩
      change x = a ∧ y = b at e
      obtain ⟨rfl,rfl⟩ := e
      exact .head _
    · exact .tail _ (ih h)

def finish (s : List Nat) : List Edge → List Nat
  | [] => s
  | e :: es => finish (e.2 :: s) es

def follows (graph : List Edge) (s : List Nat) : List Edge → Bool
  | [] => true
  | e :: es =>
    if link e graph = true ∧ has e.1 s = true then follows graph (e.2 :: s) es else false

def stable (s : List Nat) : List Edge → Bool
  | [] => true
  | e :: es => if has e.1 s = true ∧ has e.2 s = false then false else stable s es

def certify (rs : List Nat) (es trail : List Edge) :=
  if follows es rs trail then stable (finish rs trail) es else false

theorem kept (s : List Nat) (trace : List Edge) {x : Nat} (mem : x ∈ s) :
    x ∈ finish s trace := by
  induction trace generalizing s with
  | nil => exact mem
  | cons e _ ih => exact ih _ (.tail e.2 mem)

theorem grounded (rs : List Nat) (es trail : List Edge) (s : List Nat)
    (init : ∀ x ∈ s, Affected rs es x) (ok : follows es s trail = true) :
    ∀ x ∈ finish s trail, Affected rs es x := by
  induction trail generalizing s with
  | nil => exact init
  | cons e tail ih =>
    rw [follows] at ok
    split at ok
    · next good =>
      apply ih (e.2 :: s) _ ok
      intro x m
      cases m with
      | head =>
        exact .through (init _ ((found _ _).mp good.2)) (edge e es good.1)
      | tail _ raw => exact init _ raw
    · cases ok

theorem closed (s : List Nat) (es : List Edge) (ok : stable s es = true) :
    Closed (fun v => v ∈ s) es := by
  induction es with
  | nil => intro _ m; cases m
  | cons e es ih =>
    rw [stable] at ok
    split at ok
    · cases ok
    · next good =>
      intro x h a
      cases h with
      | head =>
        apply (found _ _).mp
        cases k : has e.2 s with
        | false => exact False.elim (good ⟨(found _ _).mpr a,k⟩)
        | true => rfl
      | tail _ m => exact ih ok x m a

theorem correct (rs : List Nat) (es trail : List Edge)
    (ok : certify rs es trail = true) (x : Nat) :
    x ∈ finish rs trail ↔ Affected rs es x := by
  unfold certify at ok
  split at ok
  · next walk =>
    exact ⟨grounded rs es trail rs (fun _ m => .initial m) walk x,
      least (fun v => v ∈ finish rs trail) (fun _ m => kept _ _ m) (closed _ _ ok)⟩
  · cases ok

theorem monotone {r s : List Nat} {es fs : List Edge}
    (seeds : ∀ v ∈ r, Affected s fs v) (more : ∀ e ∈ es, e ∈ fs)
    {x : Nat} (a : Affected r es x) : Affected s fs x :=
  least (Affected s fs) seeds (fun _ h k => .through k (more _ h)) a

/-- Cached closure is usable under edge additions. Deletions need a new argument. -/
theorem reuse (rs : List Nat) (es trail larger : List Edge)
    (ok : certify rs es trail = true) (more : ∀ e ∈ es, e ∈ larger) (x : Nat) :
    Affected (finish rs trail) larger x ↔ Affected rs larger x := by
  constructor
  · exact monotone (fun k h => monotone (fun _ z => .initial z) more ((correct _ _ _ ok k).mp h))
      (fun _ h => h)
  · exact monotone (fun _ m => .initial (kept _ _ m)) (fun _ h => h)

theorem cycle :
    stable [3,4] [(3,4),(4,3)] = true ∧ ¬Affected [] [(3,4),(4,3)] 3 := by
  refine ⟨rfl,?_⟩
  intro a
  have m := (correct [] [(3,4),(4,3)] [] rfl 3).mpr a
  cases m

theorem stale :
    Affected [0] [(0,1)] 1 ∧ ¬Affected [0] [] 1 := by
  refine ⟨.through (.initial (.head _)) (.head _),?_⟩
  intro a
  have m := (correct [0] [] [] rfl 1).mpr a
  exact Bool.false_ne_true ((found _ _).mpr m)

end NyeStack.Erasure
