import RamseyCounting

/- A separate consumer uses the checked threshold for all larger finite
   orders by restricting to the first six labels, preserving strict order. -/
theorem orderCriterion (n : Nat) : Forces n ↔ 6 ≤ n := by
  constructor
  · intro h
    exact Nat.le_of_not_lt fun lt => Counting.threshold.2 n lt h
  · intro large c
    let embed : Fin 6 → Fin n := fun i => ⟨i.val, Nat.lt_of_lt_of_le i.isLt large⟩
    obtain ⟨i, j, k, ij, jk, eq⟩ :=
      Counting.threshold.1 (fun a b => c (embed a) (embed b))
    exact ⟨embed i, embed j, embed k, ij, jk, eq⟩

#print axioms orderCriterion
