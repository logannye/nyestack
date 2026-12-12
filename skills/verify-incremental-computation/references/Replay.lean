/- Consider one key in one snapshot. A positive revision always identifies
   the same payload, including a deletion (none). Zero means no version yet.
   A checkpoint retains the revision even when the visible row is absent. -/
namespace Replay

def step (current incoming : Nat) : Nat := max current incoming

def advance (saved : Nat) (events : List Nat) : Nat :=
  events.foldl step saved

/-- A resumable checkpoint must include the latest deletion, if any. -/
theorem resume (xs ys : List Nat) :
    advance (advance 0 xs) ys = advance 0 (xs ++ ys) := by
  simp [advance, List.foldl_append]

/-- This characterizes the retained revision independently of the fold. -/
theorem bound (saved limit : Nat) (events : List Nat) :
    advance saved events ≤ limit ↔ saved ≤ limit ∧ ∀ r ∈ events, r ≤ limit := by
  induction events generalizing saved with
  | nil => simp [advance]
  | cons x xs ih =>
    change advance (step saved x) xs ≤ limit ↔ _
    rw [ih]
    simp only [step, Nat.max_le, List.forall_mem_cons]
    apply Iff.of_eq
    ac_rfl

def visible {α : Type} (payload : Nat → Option α) (revision : Nat) : Option (Nat × α) :=
  if revision = 0 then none else (payload revision).map (fun value => (revision, value))

/-- Arbitrary reordering and identical retries give the same retained state
    and visible answer if the delivered and expected revision sets agree. -/
theorem reconciled {α : Type} (payload : Nat → Option α) (expected delivered : List Nat)
    (same : ∀ r, r ∈ delivered ↔ r ∈ expected) :
    advance 0 delivered = advance 0 expected ∧
    visible payload (advance 0 delivered) = visible payload (advance 0 expected) := by
  have eq : advance 0 delivered = advance 0 expected := by
    apply Nat.le_antisymm
    · rw [bound]
      exact ⟨Nat.zero_le _, fun r hr =>
        ((bound 0 _ expected).mp (Nat.le_refl _)).2 r ((same r).mp hr)⟩
    · rw [bound]
      exact ⟨Nat.zero_le _, fun r hr =>
        ((bound 0 _ delivered).mp (Nat.le_refl _)).2 r ((same r).mpr hr)⟩
  exact ⟨eq, congrArg (visible payload) eq⟩

def exampleValue (r : Nat) : Option Nat := if r = 1 then some 7 else none

/-- Restoring only the visible result of a delete at revision 2 resets the
    checkpoint to zero. A delayed revision 1 would then resurrect the row. -/
theorem resurrection :
    visible exampleValue (advance 0 [2]) = none ∧
    visible exampleValue (advance (advance 0 [2]) [1]) = none ∧
    visible exampleValue (advance 0 [1]) = some (1, 7) := by
  decide

#print axioms resume
#print axioms bound
#print axioms reconciled
#print axioms resurrection
end Replay
