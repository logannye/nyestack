/-
A calibration exercise for theoretical computer science. Uses only the pinned Lean core.
A separate word for each pair can be composed into a common word at a cost.
The three-state example refutes the same-budget implication. No assertion
about the optimal general bound follows from this example.
-/
namespace Synchronization

variable {Q A : Type} (step : Q → A → Q)

/-- Letters act from left to right. Every state has a transition for every letter. -/
def run (p : Q) (w : List A) : Q := w.foldl step p

def PairBound (d : Nat) : Prop :=
  ∀ p q : Q, ∃ w : List A, w.length ≤ d ∧ run step p w = run step q w

def ResetBound (k : Nat) : Prop :=
  ∃ w : List A, w.length ≤ k ∧ ∀ p q : Q, run step p w = run step q w

theorem mergeList {d : Nat} (h : PairBound step d) (q : Q) (xs : List Q) :
    ∃ w : List A, w.length ≤ xs.length * d ∧
      ∀ p ∈ xs, run step p w = run step q w := by
  induction xs with
  | nil => exact ⟨[], Nat.zero_le _, fun _ h => nomatch h⟩
  | cons x xs ih =>
    obtain ⟨u, hu, same⟩ := ih
    obtain ⟨v, hv, merge⟩ := h (run step x u) (run step q u)
    refine ⟨u ++ v, ?_, ?_⟩
    · rw [List.length_append, List.length_cons, Nat.succ_mul]
      exact Nat.add_le_add hu hv
    · intro p hp
      simp only [run, List.foldl_append]
      rcases List.mem_cons.mp hp with e | mem
      · subst p
        exact merge
      · exact congrArg (fun r => run step r v) (same p mem)

/-- For n states enumerate a distinguished state q and the remaining n-1
states in xs. The assertion permits repetitions, charging for every entry. -/
theorem composePairs {d : Nat} (h : PairBound step d) (q : Q) (xs : List Q)
    (cover : ∀ p : Q, p = q ∨ p ∈ xs) : ResetBound step (xs.length * d) := by
  obtain ⟨w, hw, same⟩ := mergeList step h q xs
  have all : ∀ p, run step p w = run step q w := by
    intro p
    rcases cover p with e | mem
    · rw [e]
    · exact same p mem
  exact ⟨w, hw, fun p r => (all p).trans (all r).symm⟩

namespace Three
inductive State where | s0 | s1 | s2 deriving DecidableEq
inductive Letter where | a | b deriving DecidableEq
open State Letter

def move : State → Letter → State
  | s0, a => s1
  | s1, a => s2
  | s2, a => s0
  | s2, b => s0
  | q,  b => q

theorem pairs : PairBound move 3 := by
  intro p q
  cases p <;> cases q <;>
    first
    | exact ⟨[], by decide, rfl⟩
    | exact ⟨[b], by decide, rfl⟩
    | exact ⟨[a,b], by decide, rfl⟩
    | exact ⟨[a,a,b], by decide, rfl⟩

theorem four : ResetBound move 4 := by
  refine ⟨[b,a,a,b], by decide, ?_⟩
  intro p q
  cases p <;> cases q <;> rfl

private theorem splitOrbit (w : List Letter) (short : w.length ≤ 3) :
    run move s0 w ≠ run move s1 w ∨ run move s0 w ≠ run move s2 w := by
  match w with
  | [] => decide
  | [x] => cases x <;> decide
  | [x,y] => cases x <;> cases y <;> decide
  | [x,y,z] => cases x <;> cases y <;> cases z <;> decide
  | _::_::_::_::_ => simp at short

theorem noThree : ¬ ResetBound move 3 := by
  rintro ⟨w, hw, same⟩
  rcases splitOrbit w hw with h | h
  · exact h (same s0 s1)
  · exact h (same s0 s2)

theorem exampleResult : PairBound move 3 ∧ ¬ ResetBound move 3 ∧ ResetBound move 4 :=
  ⟨pairs, noThree, four⟩

end Three
#print composePairs
#print Three.exampleResult
#print axioms composePairs
#print axioms Three.exampleResult
end Synchronization

/- Two proof routes for the reset bound. The general bound is a goal, not a premise.
   This file reuses the earlier synchronization example and adds both tests below. -/
namespace Synchronization
namespace Three
open State Letter

theorem pairBudgetFails : ¬ PairBound move 2 := by
  intro h
  obtain ⟨w, hw, merge⟩ := h s0 s1
  have apart : run move s0 w ≠ run move s1 w := by
    match w with
    | [] => decide
    | [x] => cases x <;> decide
    | [x,y] => cases x <;> cases y <;> decide
    | _::_::_::_ => simp at hw
  exact apart merge

theorem threeStates :
    (∀ s : State, s = s0 ∨ s ∈ [s1, s2]) ∧
    ResetBound move 4 ∧ ¬ PairBound move 2 := by
  refine ⟨?_, four, pairBudgetFails⟩
  intro s
  cases s <;> simp

end Three

variable {Q A : Type} (step : Q → A → Q)

def Resets (w : List A) : Prop := ∀ p q, run step p w = run step q w

/-- Conditional only. The missing construction must prove a decrease
for every prefix that does not reset, at a cost covering the next word. -/
theorem fromPotential (budget : Nat) (Φ : List A → Nat) (start : Φ [] ≤ budget)
    (drop : ∀ u, ¬ Resets step u →
      ∃ v, 0 < v.length ∧ v.length + Φ (u ++ v) ≤ Φ u) :
    ResetBound step budget := by
  have complete : ∀ k : Nat, ∀ u : List A, Φ u ≤ k →
      ∃ w : List A, w.length ≤ u.length + Φ u ∧ Resets step w := by
    intro k
    induction k with
    | zero =>
      intro u hu
      by_cases done : Resets step u
      · exact ⟨u, Nat.le_add_right _ _, done⟩
      · obtain ⟨v, hv, decrease⟩ := drop u done
        omega
    | succ k ih =>
      intro u hu
      by_cases done : Resets step u
      · exact ⟨u, Nat.le_add_right _ _, done⟩
      · obtain ⟨v, hv, decrease⟩ := drop u done
        obtain ⟨w, hw, final⟩ := ih (u ++ v) (by omega)
        rw [List.length_append] at hw
        exact ⟨w, by omega, final⟩
  obtain ⟨w, hw, done⟩ := complete budget [] start
  exact ⟨w, Nat.le_trans (by simpa using hw : w.length ≤ Φ []) start, done⟩

#print axioms Three.threeStates
#print axioms fromPotential
#check Three.threeStates
#check fromPotential
end Synchronization
