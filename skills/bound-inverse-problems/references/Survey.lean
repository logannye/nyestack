import Init

/-!
A synthetic survey with two source types and no background.
The positive integer weights a and b describe the source population.
Detection efficiencies are 1 and p/q respectively. Only the ratio of
expected detections is known, exactly 4 to 1. No sampled counts enter.
-/

namespace Survey

/-- There is an efficiency p/q between 1/4 and 1/2 consistent with the ratio. -/
def Compatible (a b : Nat) : Prop :=
  0 < b ∧ ∃ p q : Nat, 0 < q ∧ q ≤ 4 * p ∧ 2 * p ≤ q ∧ a * q = (4 * p) * b

-- The direct induction keeps this small example free of additional logical axioms.
private theorem regroup (a b c : Nat) : a * b * c = a * (b * c) := by
  induction c with
  | zero => rfl
  | succ c ih =>
    exact (congrArg (fun t => t + a * b) ih).trans (Nat.mul_add a (b * c) b).symm

/-- Every compatible population has at least as much A as B and at most
twice as much. Each integer pair inside these bounds is attainable. -/
theorem identifiedSet (a b : Nat) :
    Compatible a b ↔ 0 < b ∧ b ≤ a ∧ a ≤ 2 * b := by
  constructor
  · intro h
    obtain ⟨hb, p, q, hq, hlo, hhi, he⟩ := h
    refine ⟨hb, Nat.le_of_mul_le_mul_right ?_ hq, Nat.le_of_mul_le_mul_right ?_ hq⟩
    · calc
        b * q = q * b := Nat.mul_comm _ _
        _ ≤ (4 * p) * b := Nat.mul_le_mul_right b hlo
        _ = a * q := he.symm
    · have hu : 4 * p ≤ 2 * q := by
        have h := Nat.mul_le_mul_left 2 hhi
        rw [← regroup] at h
        exact h
      calc
        a * q = (4 * p) * b := he
        _ ≤ (2 * q) * b := Nat.mul_le_mul_right b hu
        _ = (2 * b) * q := by rw [regroup, Nat.mul_comm q b, ← regroup]
  · intro h
    obtain ⟨hb, hlo, hhi⟩ := h
    refine ⟨hb, a, 4 * b, Nat.mul_pos (by decide) hb, Nat.mul_le_mul_left 4 hlo, ?_, ?_⟩
    · have h := Nat.mul_le_mul_left 2 hhi
      rw [← regroup] at h
      exact h
    · rw [← regroup, Nat.mul_comm a 4]

/-- Equal total source weights can give the same ratio with different compositions. -/
theorem ambiguity : Compatible 3 3 ∧ Compatible 4 2 ∧ 3 + 3 = 4 + 2 ∧ 3 ≠ 4 :=
  ⟨⟨by decide, 1, 4, by decide⟩, ⟨by decide, 1, 2, by decide⟩, by decide⟩

/-- Reading the detection ratio as the source ratio fails in this model. -/
theorem excluded : ¬ Compatible 4 1 :=
  fun h => absurd ((identifiedSet 4 1).mp h).2.2 (by decide)

end Survey

#print axioms Survey.identifiedSet
#print axioms Survey.ambiguity
#print axioms Survey.excluded
