import EngineTrace

/-! A recipient registers a checked application in one linearized local event.
Identities stand for exact, immutable records. The project controls its own latest cut.
An operation lookup can recover a lost acknowledgement, never grant a fresh use. -/
namespace NyeStack.ProjectUse
open EngineRead
set_option genInjectivity false
attribute [local instance high] EngineRead.member

/-- All fields are compared, including the generation of an assignment to the same worker. -/
structure Grant where
  destination : Nat
  plan : Nat
  generation : Nat
  worker : Nat
  attempt : Nat
  lease : Nat
  deriving DecidableEq

structure Binding where
  chosen : Selection
  policy : Nat
  evidence : Nat
  artifact : Nat
  interpretation : Nat
  deriving DecidableEq

structure Intent where
  operation : Nat
  grant : Grant
  binding : Binding
  deriving DecidableEq

/-- A controller snapshot under the write lock. Scope includes the complete head
and acquisition. The independent destination binds the exact selected derivation. -/
structure Context where
  active : Grant
  requested : Binding
  enabled : Bool
  available : Bool
  occupied : Bool
  state : EngineRead.State

def Permitted (c : Context) (i : Intent) :=
  i.grant = c.active ∧ i.binding = c.requested ∧ c.occupied = false ∧
    Eligible c.requested.chosen i.binding.chosen (c.enabled && c.available) c.state.dead c.state.rows

def admits (c : Context) (i : Intent) : Bool :=
  decide (i.grant = c.active ∧ i.binding = c.requested ∧ c.occupied = false) &&
    read c.requested.chosen i.binding.chosen (c.enabled && c.available) c.state.dead c.state.rows

theorem both {a b : Bool} : (a && b) = true ↔ a = true ∧ b = true := by
  cases a
  · exact ⟨(fun h => nomatch h), (fun h => nomatch h.1)⟩
  · exact ⟨fun h => ⟨rfl, h⟩, fun h => h.2⟩

theorem admits_iff (c : Context) (i : Intent) : admits c i = true ↔ Permitted c i := by
  constructor
  · intro ok
    obtain ⟨g, a⟩ := both.mp ok
    obtain ⟨e, f, p⟩ := of_decide_eq_true g
    exact ⟨e, f, p, (read_iff _ _ _ _ _).mp a⟩
  · intro ok
    exact both.mpr ⟨decide_eq_true ⟨ok.1, ok.2.1, ok.2.2.1⟩,
      (read_iff _ _ _ _ _).mpr ok.2.2.2⟩

/-- A proof accepted in an earlier context can only be used via the new check. -/
theorem application {c : Context} {i : Intent} {meaning : Nat → Prop} {target : Prop}
    {p : Profile} {es : List Edit} (trace : replay p es = some c.state)
    (ok : admits c i = true) (answer : Statement meaning i.binding.chosen.row)
    (adapter : Statement meaning c.requested.chosen.row → target) :
    History p es c.state ∧ Permitted c i ∧ target := by
  have permit := (admits_iff c i).mp ok
  have used := consume (attach meaning (both.mp ok).2 answer) adapter
  exact ⟨(replay_iff _ _ _).mp trace, permit, used.2⟩

theorem exact_lease {c : Context} {i : Intent} (h : admits c i = true) :
    i.grant.lease = c.active.lease ∧ i.grant.attempt = c.active.attempt ∧
    i.grant.generation = c.active.generation ∧ c.enabled = true ∧ c.available = true := by
  have q := (admits_iff _ _).mp h
  exact ⟨congrArg Grant.lease q.1, congrArg Grant.attempt q.1, congrArg Grant.generation q.1,
    both.mp q.2.2.2.2.1⟩

theorem exact_cut {c : Context} {i : Intent} (h : admits c i = true) :
    i.binding.chosen.scope = c.requested.chosen.scope ∧
    i.binding.chosen.row = c.requested.chosen.row ∧
    Derives c.state.dead c.state.rows i.binding.chosen.row.version := by
  have q := (admits_iff _ _).mp h
  rw [q.2.1]
  exact ⟨rfl, rfl, q.2.2.2.2.2.2.2⟩

abbrev Log := List Intent

def find (key : Nat) : Log → Option Intent
  | [] => none
  | i :: rest => if key = i.operation then some i else find key rest

inductive Result where
  | committed | known | conflict | refused
  deriving DecidableEq

def step (c : Context) (i : Intent) (log : Log) : Result × Log :=
  match find i.operation log with
  | some old => (if old = i then .known else .conflict, log)
  | none => if admits c i then (.committed, i :: log) else (.refused, log)

theorem committed_iff (c : Context) (i : Intent) (log : Log) :
    (step c i log).1 = .committed ↔ find i.operation log = none ∧ Permitted c i := by
  cases old : find i.operation log with
  | some prior =>
    rw [step, old]
    change (if prior = i then Result.known else .conflict) = .committed ↔ _
    constructor
    · intro eq
      split at eq <;> cases eq
    · exact fun h => nomatch h.1
  | none =>
    rw [step, old]
    change (if admits c i then (Result.committed, i :: log) else (.refused, log)).1 = .committed ↔ _
    split
    · next h => exact ⟨fun _ => ⟨rfl, (admits_iff _ _).mp h⟩, fun _ => rfl⟩
    · next h =>
      exact ⟨(fun e => nomatch e), fun p => False.elim (h ((admits_iff _ _).mpr p.2))⟩

theorem once (c : Context) (i : Intent) (log : Log)
    (ok : (step c i log).1 = .committed) :
    (step c i log).2 = i :: log ∧ find i.operation (step c i log).2 = some i := by
  obtain ⟨old, permit⟩ := (committed_iff _ _ _).mp ok
  have e : step c i log = (.committed, i :: log) := by
    rw [step, old]
    change (if admits c i then (Result.committed, i :: log) else (.refused, log)) = _
    split
    · rfl
    · next h => exact False.elim (h ((admits_iff _ _).mpr permit))
  rw [e]
  refine ⟨rfl, ?_⟩
  change find _ (i :: log) = _
  rw [find]
  split
  · rfl
  · next h => exact False.elim (h rfl)

theorem retry (c : Context) (i : Intent) (log : Log) (old : find i.operation log = some i) :
    step c i log = (.known, log) := by
  rw [step, old]
  change ((if i = i then Result.known else .conflict), log) = _
  split
  · rfl
  · next h => exact False.elim (h rfl)

theorem conflict (c : Context) (i prior : Intent) (log : Log)
    (old : find i.operation log = some prior) (different : prior ≠ i) :
    step c i log = (.conflict, log) := by
  rw [step, old]
  change ((if prior = i then Result.known else .conflict), log) = _
  split
  · next h => exact False.elim (different h)
  · rfl

theorem preserved (c : Context) (i prior : Intent) (log : Log) (k : Nat)
    (old : find k log = some prior) : find k (step c i log).2 = some prior := by
  cases lookup : find i.operation log with
  | some _ => rw [step, lookup]; exact old
  | none =>
    have neq : k ≠ i.operation := fun h => by rw [← h, old] at lookup; cases lookup
    rw [step, lookup]
    change find k (if admits c i then (Result.committed, i :: log) else (.refused, log)).2 = _
    split
    · change find k (i :: log) = _
      rw [find]
      split
      · next h => exact False.elim (neq h)
      · exact old
    · exact old

/-- Arbitrarily many intervening grants, retries and other requests cannot
give an operation a second result. The log must be retained without rollback. -/
def run (log : Log) : List (Context × Intent) → Log
  | [] => log
  | (c,i) :: xs => run (step c i log).2 xs

theorem durable (i : Intent) (log : Log) (xs : List (Context × Intent))
    (old : find i.operation log = some i) : find i.operation (run log xs) = some i := by
  induction xs generalizing log with
  | nil => exact old
  | cons x xs ih =>
    obtain ⟨c,j⟩ := x
    exact ih _ (preserved c j i log _ old)

theorem lost_reply (c c' : Context) (i : Intent) (log : Log) (xs : List (Context × Intent))
    (ok : (step c i log).1 = .committed) :
    let later := run (step c i log).2 xs
    step c' i later = (.known, later) :=
  retry _ _ _ (durable _ _ _ (once c i log ok).2)

end NyeStack.ProjectUse
