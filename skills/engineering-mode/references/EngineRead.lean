/-!
A receiver checks one specific derivation at one specific cut. Rows are newest first.
The caller supplies the authenticated cut, the interpretation and the grant. Identifiers
refer to exact records in that interpretation. No assumption about hash injectivity,
journal freshness, persistence or permission to act is a theorem of this module.
-/
namespace NyeStack.EngineRead

/-- Keep the decision procedure constructive across both supported Lean versions. -/
@[reducible] def member {α : Type} [DecidableEq α] (x : α) : (xs : List α) → Decidable (x ∈ xs)
  | [] => isFalse (fun h => nomatch h)
  | a :: xs =>
    if h : x = a then isTrue (h.symm ▸ List.Mem.head xs)
    else match member x xs with
      | isTrue e => isTrue (.tail _ e)
      | isFalse e => isFalse (by
          intro m
          cases m with
          | head => exact h rfl
          | tail _ i => exact e i)

attribute [local instance high] member

-- Unused generated constructor equivalences would require propositional extensionality.
set_option genInjectivity false

structure Row where
  version : Nat
  origin : Nat
  claim : Nat
  affirmative : Bool
  premises : List Nat
  deriving DecidableEq

structure Scope where
  provider : Nat
  theory : Nat
  run : Nat
  head : Nat
  acquisition : Nat
  request : Nat
  consumer : Nat
  purpose : Nat
  epoch : Nat
  deriving DecidableEq

structure Selection where
  scope : Scope
  row : Row
  deriving DecidableEq

/-- Strictly earlier witnesses give a finite derivation even for malformed cyclic input. -/
def Derives (dead : List Nat) : List Row → Nat → Prop
  | [], _ => False
  | r :: rs, k =>
    (r.version = k ∧ r.origin ∉ dead ∧ ∀ i ∈ r.premises, Derives dead rs i) ∨
    Derives dead rs k

def ready (haveIds : List Nat) : List Nat → Bool
  | [] => true
  | n :: ns => if n ∈ haveIds then ready haveIds ns else false

def live (dead : List Nat) : List Row → List Nat
  | [] => []
  | r :: rs =>
    let earlier := live dead rs
    if r.origin ∈ dead then earlier
    else if ready earlier r.premises then r.version :: earlier else earlier

theorem ready_iff (xs ns : List Nat) :
    ready xs ns = true ↔ ∀ n ∈ ns, n ∈ xs := by
  induction ns with
  | nil => exact ⟨fun _ n h => (nomatch h), fun _ => rfl⟩
  | cons a as ih =>
    rw [ready]
    split
    · next ha =>
      constructor
      · intro h n i
        cases i with
        | head => exact ha
        | tail _ j => exact ih.mp h n j
      · exact fun h => ih.mpr fun n i => h n (.tail _ i)
    · next ha => exact ⟨fun h => (nomatch h), fun h => False.elim (ha (h a (.head _)))⟩

theorem live_iff (dead : List Nat) (rs : List Row) (k : Nat) :
    k ∈ live dead rs ↔ Derives dead rs k := by
  induction rs generalizing k with
  | nil => exact ⟨fun h => (nomatch h), fun h => False.elim h⟩
  | cons r rs ih =>
    rw [live, Derives]
    dsimp (config := { failIfUnchanged := false }) only
    have premises : ready (live dead rs) r.premises = true ↔
        ∀ i ∈ r.premises, Derives dead rs i :=
      ⟨fun h i e => (ih i).mp ((ready_iff _ _).mp h i e),
       fun h => (ready_iff _ _).mpr fun i e => (ih i).mpr (h i e)⟩
    split
    · next revoked =>
      exact ⟨fun h => .inr ((ih k).mp h), fun h =>
        h.elim (fun p => False.elim (p.2.1 revoked)) (ih k).mpr⟩
    · next current =>
      split
      · next ok =>
        constructor
        · intro h
          cases h with
          | head => exact .inl ⟨rfl, current, premises.mp ok⟩
          | tail _ i => exact .inr ((ih k).mp i)
        · intro h
          cases h with
          | inl p => rw [← p.1]; exact .head _
          | inr p => exact .tail _ ((ih k).mpr p)
      · next no =>
        exact ⟨fun h => .inr ((ih k).mp h), fun h =>
          h.elim (fun p => False.elim (no (premises.mpr p.2.2))) (ih k).mpr⟩

/-- More withdrawals alone cannot create support. -/
theorem restrict (small large : List Nat) (more : ∀ i ∈ small, i ∈ large)
    (rs : List Row) (k : Nat) (h : Derives large rs k) : Derives small rs k := by
  induction rs generalizing k with
  | nil => exact False.elim h
  | cons r rs ih =>
    rw [Derives] at h ⊢
    exact h.elim (fun p => .inl ⟨p.1, fun e => p.2.1 (more _ e),
      fun i m => ih i (p.2.2 i m)⟩) (fun p => .inr (ih k p))

/-- Any cut through the dependency graph suffices. A new proof with a different
    version cannot repair an old edge, even when it proves the same proposition. -/
theorem excludes (dead : List Nat) (rs : List Row) (lost : Nat → Prop)
    (cut : ∀ r ∈ rs, lost r.version → r.origin ∈ dead ∨ ∃ i ∈ r.premises, lost i)
    (k : Nat) (h : Derives dead rs k) : ¬ lost k := by
  induction rs generalizing k with
  | nil => exact False.elim h
  | cons r rs ih =>
    have step := ih (fun t m => cut t (.tail _ m))
    rw [Derives] at h
    intro hk
    cases h with
    | inr p => exact step k p hk
    | inl p =>
      cases cut r (.head _) (p.1.symm ▸ hk) with
      | inl e => exact p.2.1 e
      | inr e =>
        obtain ⟨i, m, hi⟩ := e
        exact step i (p.2.2 i m) hi

/-- Domain-specific validity is an explicit premise at every application. -/
theorem interpret (dead : List Nat) (rs : List Row) (meaning : Nat → Prop)
    (rule : ∀ r ∈ rs, (∀ i ∈ r.premises, meaning i) → meaning r.version)
    (k : Nat) (h : Derives dead rs k) : meaning k := by
  induction rs generalizing k with
  | nil => exact False.elim h
  | cons r rs ih =>
    have step := ih (fun t m => rule t (.tail _ m))
    rw [Derives] at h
    exact h.elim (fun p => p.1 ▸ rule r (.head _) (fun i m => step i (p.2.2 i m))) (step k)

def read (want seen : Selection) (grant : Bool) (dead : List Nat) (rs : List Row) :=
  decide (want = seen ∧ grant = true ∧ (rs.map Row.version).Nodup ∧
    want.row ∈ rs ∧ want.row.version ∈ live dead rs)

def Eligible (want seen : Selection) (grant : Bool) (dead : List Nat) (rs : List Row) :=
  want = seen ∧ grant = true ∧ (rs.map Row.version).Nodup ∧
    want.row ∈ rs ∧ Derives dead rs want.row.version

theorem read_iff (want seen : Selection) (grant : Bool) (dead : List Nat) (rs : List Row) :
    read want seen grant dead rs = true ↔ Eligible want seen grant dead rs := by
  constructor
  · intro h
    obtain ⟨e, g, u, m, p⟩ := of_decide_eq_true h
    exact ⟨e, g, u, m, (live_iff _ _ _).mp p⟩
  · intro h
    exact decide_eq_true ⟨h.1, h.2.1, h.2.2.1, h.2.2.2.1, (live_iff _ _ _).mpr h.2.2.2.2⟩

def atIndex : List Nat → Nat → Option Nat
  | [], _ => none
  | n :: _, 0 => some n
  | _ :: ns, i+1 => atIndex ns i

theorem occurrence {want seen : Selection} {grant : Bool} {dead : List Nat} {rs : List Row}
    (ok : read want seen grant dead rs = true) (i : Nat) :
    seen.scope = want.scope ∧ atIndex seen.row.premises i = atIndex want.row.premises i := by
  cases ((read_iff _ _ _ _ _).mp ok).1
  exact ⟨rfl, rfl⟩

/-- The recipient interprets an unsigned claim in its own theory. -/
def Statement (meaning : Nat → Prop) (r : Row) : Prop :=
  match r.affirmative with
  | true => meaning r.claim
  | false => ¬ meaning r.claim

/-- A proof of the selected version's signed statement is required in addition
    to eligibility. A positive and negative observation cannot be exchanged. -/
theorem attach {want seen : Selection} {grant : Bool} {dead : List Nat} {rs : List Row}
    (meaning : Nat → Prop) (ok : read want seen grant dead rs = true)
    (term : Statement meaning seen.row) :
    Eligible want seen grant dead rs ∧ Statement meaning want.row := by
  have exactRead := (read_iff _ _ _ _ _).mp ok
  exact ⟨exactRead, exactRead.1.symm ▸ term⟩

/-- Compose at the exact receiving statement, retaining the original scope
    and the same checkpoint. Neither step grants authority to act. -/
theorem consume {want seen : Selection} {grant : Bool} {dead : List Nat} {rs : List Row}
    {meaning : Nat → Prop} {Q : Prop}
    (answer : Eligible want seen grant dead rs ∧ Statement meaning want.row)
    (use : Statement meaning want.row → Q) :
    Eligible want seen grant dead rs ∧ Q :=
  ⟨answer.1, use answer.2⟩

end NyeStack.EngineRead
