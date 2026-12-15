import Std

-- An undirected edge is read only in increasing order. Diagonal and reverse
-- entries are unused. Every assignment to unordered pairs extends to a table.
def Triangle {n : Nat} (c : Fin n → Fin n → Bool) : Prop :=
  ∃ i j k : Fin n, i < j ∧ j < k ∧ c i j = c i k ∧ c i k = c j k

def Forces (n : Nat) : Prop := ∀ c : Fin n → Fin n → Bool, Triangle c

-- Of five edges incident to vertex zero, some three have the same color.
theorem threeOfFive : ∀ a b c d e : Bool,
    (a = b ∧ b = c) ∨ (a = b ∧ b = d) ∨ (a = b ∧ b = e) ∨
    (a = c ∧ c = d) ∨ (a = c ∧ c = e) ∨ (a = d ∧ d = e) ∨
    (b = c ∧ c = d) ∨ (b = c ∧ c = e) ∨ (b = d ∧ d = e) ∨
    (c = d ∧ d = e) := by decide

theorem remainingColor : ∀ a b c d : Bool,
    a ≠ b → a ≠ c → a ≠ d → b = c ∧ c = d := by decide

-- Either an edge among the three completes a triangle with zero,
-- or those three vertices form a triangle of the other color.
theorem fan (c : Fin 6 → Fin 6 → Bool) (i j k : Fin 6)
    (hi : 0 < i) (ij : i < j) (jk : j < k)
    (same : c 0 i = c 0 j ∧ c 0 j = c 0 k) : Triangle c := by
  have ik := Fin.lt_trans ij jk
  have hj := Fin.lt_trans hi ij
  by_cases a : c 0 i = c i j
  · exact ⟨0, i, j, hi, ij, same.1, same.1.symm.trans a⟩
  by_cases b : c 0 i = c i k
  · have eq := same.1.trans same.2
    exact ⟨0, i, k, hi, ik, eq, eq.symm.trans b⟩
  by_cases d : c 0 i = c j k
  · exact ⟨0, j, k, hj, jk, same.2, (same.1.trans same.2).symm.trans d⟩
  exact ⟨i, j, k, ij, jk, remainingColor _ _ _ _ a b d⟩

theorem upper : Forces 6 := by
  intro c
  rcases threeOfFive (c 0 1) (c 0 2) (c 0 3) (c 0 4) (c 0 5) with
    h | h | h | h | h | h | h | h | h | h
  · exact fan c 1 2 3 (by decide) (by decide) (by decide) h
  · exact fan c 1 2 4 (by decide) (by decide) (by decide) h
  · exact fan c 1 2 5 (by decide) (by decide) (by decide) h
  · exact fan c 1 3 4 (by decide) (by decide) (by decide) h
  · exact fan c 1 3 5 (by decide) (by decide) (by decide) h
  · exact fan c 1 4 5 (by decide) (by decide) (by decide) h
  · exact fan c 2 3 4 (by decide) (by decide) (by decide) h
  · exact fan c 2 3 5 (by decide) (by decide) (by decide) h
  · exact fan c 2 4 5 (by decide) (by decide) (by decide) h
  · exact fan c 3 4 5 (by decide) (by decide) (by decide) h

-- On vertices 0 through 4 color the pentagon and its diagonals differently.
def pentagon (i j : Fin 5) : Bool :=
  decide (j.val = i.val + 1 ∨ j.val = i.val + 4)

theorem avoid : ∀ i j k : Fin 5, i < j → j < k →
    ¬ (pentagon i j = pentagon i k ∧ pentagon i k = pentagon j k) := by decide

theorem lower (n : Nat) (hn : n < 6) : ¬ Forces n := by
  let embed : Fin n → Fin 5 := fun i => ⟨i.val, Nat.lt_of_lt_of_le i.isLt (Nat.le_of_lt_succ hn)⟩
  intro h
  obtain ⟨i, j, k, ij, jk, same⟩ := h (fun i j => pentagon (embed i) (embed j))
  exact avoid (embed i) (embed j) (embed k) ij jk same

theorem ramsey33 : Forces 6 ∧ ∀ n : Nat, n < 6 → ¬ Forces n :=
  ⟨upper, lower⟩

-- Check the exact target again without the two shorthand definitions.
theorem target :
    (∀ c : Fin 6 → Fin 6 → Bool,
      ∃ i j k : Fin 6, i < j ∧ j < k ∧ c i j = c i k ∧ c i k = c j k) ∧
    (∀ n : Nat, n < 6 → ¬ (∀ c : Fin n → Fin n → Bool,
      ∃ i j k : Fin n, i < j ∧ j < k ∧ c i j = c i k ∧ c i k = c j k)) :=
  ramsey33

#print axioms upper
#print axioms lower
#print axioms target
#print target

-- Negative control. Weakening both strict inequalities permits one vertex
-- to play all three roles, so even a table on five vertices now passes.
def RepeatedAllowed (n : Nat) : Prop :=
  ∀ c : Fin n → Fin n → Bool, ∃ i j k : Fin n,
    i ≤ j ∧ j ≤ k ∧ c i j = c i k ∧ c i k = c j k

theorem separates : RepeatedAllowed 5 ∧ ¬ Forces 5 := by
  refine ⟨?_, lower 5 (by decide)⟩
  intro _
  exact ⟨0, 0, 0, by decide, by decide, rfl, rfl⟩

#print axioms separates
