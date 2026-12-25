import Std

/- One destination under a controller lock. Numbers stand for exact identities.
   The plan identity commits to the authority, policy, generation and immutable subject.
   The adapter checks current evidence, payload and execution environment separately. -/
namespace Publication

structure Grant where
  plan : Nat
  lease : Nat
  worker : Nat
  attempt : Nat

def permits (active : Bool) (current proposed : Grant) (time expires : Nat) (spent : Bool) : Bool :=
  active && current.plan == proposed.plan && current.lease == proposed.lease &&
  current.worker == proposed.worker && current.attempt == proposed.attempt &&
  decide (time < expires) && !spent

theorem exact (active : Bool) (current proposed : Grant) (time expires : Nat) (spent : Bool) :
    permits active current proposed time expires spent = true ↔
    active = true ∧ current = proposed ∧ time < expires ∧ spent = false := by
  letI : LawfulBEq Nat := { rfl := Nat.beq_refl _, eq_of_beq := Nat.eq_of_beq_eq_true }
  cases current
  cases proposed
  simp [permits, and_assoc]

theorem replaced (current old : Grant) (time expires : Nat)
    (changed : current.lease ≠ old.lease ∨ current.plan ≠ old.plan) :
    permits true current old time expires false = false := by
  have unequal : current ≠ old := by
    intro equal
    subst old
    simp at changed
  simp [Bool.eq_false_iff, exact, unequal]

theorem expired (current proposed : Grant) (time expires : Nat) (late : expires ≤ time) :
    permits true current proposed time expires false = false := by
  simp [Bool.eq_false_iff, exact, Nat.not_lt.mpr late]

theorem cannotRepeat (current proposed : Grant) (time expires : Nat) :
    permits true current proposed time expires true = false := by
  simp [permits]

theorem reconsider (replacement : Grant) (time expires : Nat) (early : time < expires) :
    permits true replacement replacement time expires false = true :=
  (exact _ _ _ _ _ _).mpr ⟨rfl, rfl, early, rfl⟩

#print axioms exact
#print axioms replaced
#print axioms expired
#print axioms cannotRepeat
#print axioms reconsider
end Publication
