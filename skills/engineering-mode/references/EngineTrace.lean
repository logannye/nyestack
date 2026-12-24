import EngineRead

/-! Typed journal projection. The receiver supplies the approved signature
    dictionary and the decoded edits in newest-first order. -/
namespace NyeStack.EngineRead

set_option genInjectivity false
attribute [local instance high] member

structure Profile where
  resultType : Nat → Nat
  rule : Nat → Nat

structure State where
  dead : List Nat
  rows : List Row
  deriving DecidableEq

inductive Edit where
  | issue (r : Row)
  | withdraw (r : Row)
  | restore (original fresh : Row)

def empty : State := ⟨[], []⟩

def update (s : State) : Edit → State
  | .issue r | .restore _ r => ⟨s.dead, r :: s.rows⟩
  | .withdraw r => ⟨r.origin :: s.dead, s.rows⟩

/-- Each version is immutable. Every occurrence must already have support. -/
def CanAdd (s : State) (r : Row) :=
  r.version ∉ s.rows.map Row.version ∧ r.origin ∉ s.dead ∧
  ∀ k ∈ r.premises, Derives s.dead s.rows k

def canAdd (s : State) (r : Row) :=
  decide (r.version ∉ s.rows.map Row.version ∧ r.origin ∉ s.dead ∧
    ready (live s.dead s.rows) r.premises = true)

theorem canAdd_iff (s : State) (r : Row) : canAdd s r = true ↔ CanAdd s r := by
  constructor
  · intro h
    obtain ⟨fresh, safe, all⟩ := of_decide_eq_true h
    exact ⟨fresh, safe, fun k m => (live_iff _ _ k).mp ((ready_iff _ _).mp all k m)⟩
  · intro h
    exact decide_eq_true ⟨h.1, h.2.1, (ready_iff _ _).mpr fun k m =>
      (live_iff _ _ k).mpr (h.2.2 k m)⟩

def vacant (origin : Nat) (ids : List Nat) : List Row → Bool
  | [] => true
  | r :: rs => if r.origin = origin ∧ r.version ∈ ids then false else vacant origin ids rs

theorem vacant_iff (origin : Nat) (s : State) (rs : List Row) :
    vacant origin (live s.dead s.rows) rs = true ↔
      ∀ r ∈ rs, r.origin = origin → ¬ Derives s.dead s.rows r.version := by
  induction rs with
  | nil => exact ⟨fun _ r m => (nomatch m), fun _ => rfl⟩
  | cons r rs ih =>
    rw [vacant]
    split
    · next yes => exact ⟨fun h => (nomatch h), fun h =>
        False.elim (h r (.head _) yes.1 ((live_iff _ _ _).mp yes.2))⟩
    · next no =>
      constructor
      · intro h x m e
        cases m with
        | head => exact fun liveNow => no ⟨e, (live_iff _ _ _).mpr liveNow⟩
        | tail _ i => exact ih.mp h x i e
      · exact fun h => ih.mpr fun x i => h x (.tail _ i)

/-- The replacement may change premise versions, preserving the method,
    ordered telescope of result types, conclusion and sign. -/
abbrev SameRule (p : Profile) (s : State) (old new : Row) :=
  old ∈ s.rows ∧ old.version = old.origin ∧ new.origin = old.version ∧
  old.premises ≠ [] ∧ old.claim = new.claim ∧ old.affirmative = new.affirmative ∧
  p.rule old.version = p.rule new.version ∧ p.resultType old.version = p.resultType new.version ∧
  old.premises.map p.resultType = new.premises.map p.resultType

def Law (p : Profile) (s : State) : Edit → Prop
  | .issue r => CanAdd s r ∧ r.origin = r.version
  | .withdraw r => r ∈ s.rows ∧ Derives s.dead s.rows r.version
  | .restore old r => CanAdd s r ∧ SameRule p s old r ∧
      ∀ t ∈ s.rows, t.origin = old.origin → ¬ Derives s.dead s.rows t.version

def valid (p : Profile) (s : State) : Edit → Bool
  | .issue r => decide (canAdd s r = true ∧ r.origin = r.version)
  | .withdraw r => decide (r ∈ s.rows ∧ r.version ∈ live s.dead s.rows)
  | .restore old r => decide (canAdd s r = true ∧ SameRule p s old r ∧
      vacant old.origin (live s.dead s.rows) s.rows = true)

theorem valid_iff (p : Profile) (s : State) (e : Edit) :
    valid p s e = true ↔ Law p s e := by
  cases e with
  | issue r =>
    rw [valid, Law]
    constructor
    · intro h
      obtain ⟨ok, e⟩ := of_decide_eq_true h
      exact ⟨(canAdd_iff _ _).mp ok, e⟩
    · exact fun h => decide_eq_true ⟨(canAdd_iff _ _).mpr h.1, h.2⟩
  | withdraw r =>
    rw [valid, Law]
    constructor
    · intro h
      obtain ⟨m, a⟩ := of_decide_eq_true h
      exact ⟨m, (live_iff _ _ _).mp a⟩
    · exact fun h => decide_eq_true ⟨h.1, (live_iff _ _ _).mpr h.2⟩
  | restore old r =>
    rw [valid, Law]
    constructor
    · intro h
      obtain ⟨ok, e, v⟩ := of_decide_eq_true h
      exact ⟨(canAdd_iff _ _).mp ok, e, (vacant_iff old.origin s s.rows).mp v⟩
    · exact fun h => decide_eq_true ⟨(canAdd_iff _ _).mpr h.1, h.2.1,
        (vacant_iff old.origin s s.rows).mpr h.2.2⟩

inductive History (p : Profile) : List Edit → State → Prop where
  | start : History p [] empty
  | step {es s e} : History p es s → Law p s e → History p (e :: es) (update s e)

def replay (p : Profile) : List Edit → Option State
  | [] => some empty
  | e :: es => (replay p es).bind fun s =>
      if valid p s e then some (update s e) else none

theorem replay_iff (p : Profile) (es : List Edit) (s : State) :
    replay p es = some s ↔ History p es s := by
  constructor
  · induction es generalizing s with
    | nil =>
      intro h
      cases h
      exact .start
    | cons e es ih =>
      rw [replay]
      cases prior : replay p es with
      | none => exact fun h => (nomatch h)
      | some t =>
        change (if valid p t e then some (update t e) else none) = some s → _
        split
        · next ok =>
          intro h
          cases h
          exact .step (ih t prior) ((valid_iff p t e).mp ok)
        · exact fun h => (nomatch h)
  · intro history
    induction history with
    | start => rfl
    | @step es t e _ law ih =>
      rw [replay, ih]
      change (if valid p t e then some (update t e) else none) = _
      split
      · rfl
      · next no => exact False.elim (no ((valid_iff _ _ _).mpr law))

theorem certify {p : Profile} {es : List Edit} {s : State} {want seen : Selection} {grant : Bool}
    (meaning : Nat → Prop) (trace : replay p es = some s)
    (ok : read want seen grant s.dead s.rows = true) (term : Statement meaning seen.row) :
    History p es s ∧ Eligible want seen grant s.dead s.rows ∧ Statement meaning want.row :=
  ⟨(replay_iff p es s).mp trace, attach meaning ok term⟩

end NyeStack.EngineRead
