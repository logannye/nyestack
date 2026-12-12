/- The snapshot contains one occurrence per record ID and uses one strict total
   order, including ties, for exact top-k. The inclusion argument itself needs
   only that every stage compares the same records by the same relation. -/
namespace Selection

variable {α : Type}

def wins (better : α → α → Bool) (xs : List α) (k : Nat) (x : α) : Bool :=
  decide ((xs.filter fun y => better y x).length < k)

def forwarded (better : α → α → Bool) (shard : α → Nat) (xs : List α) (k : Nat) : List α :=
  xs.filter fun x => wins better (xs.filter fun y => shard y == shard x) k x

/-- Every global winner survives local truncation. The snapshot order is immaterial. -/
theorem survives (better : α → α → Bool) (shard : α → Nat) (xs : List α) (k : Nat) (x : α)
    (present : x ∈ xs) (winner : wins better xs k x = true) :
    x ∈ forwarded better shard xs k := by
  apply List.mem_filter.mpr
  refine ⟨present, ?_⟩
  unfold wins at *
  have subset : (xs.filter fun y => shard y == shard x).Sublist xs := List.filter_sublist
  exact decide_eq_true (Nat.lt_of_le_of_lt
    (subset.filter (fun y => better y x)).length_le (of_decide_eq_true winner))

/-- Write the snapshot in the promised global order. Reranking the retained records by
    that same order is stable filtering, so its first k records are unchanged. -/
theorem preserve (better : α → α → Bool) (shard : α → Nat) (xs : List α) (k : Nat)
    (size : k ≤ xs.length) (ranked : ∀ x ∈ xs.take k, wins better xs k x = true) :
    (forwarded better shard xs k).take k = xs.take k := by
  let send := fun x => wins better (xs.filter fun y => shard y == shard x) k x
  have retained : (xs.take k).filter send = xs.take k := by
    apply List.filter_eq_self.mpr
    intro x hx
    exact (List.mem_filter.mp (survives better shard xs k x (List.mem_of_mem_take hx) (ranked x hx))).2
  have split : forwarded better shard xs k = (xs.take k).filter send ++ (xs.drop k).filter send := by
    rw [← List.filter_append, List.take_append_drop]
    rfl
  have enough : k ≤ (xs.take k).length := by
    rw [List.length_take_of_le size]
    exact Nat.le_refl _
  rw [split, retained, List.take_append_of_le_length enough, List.take_take, Nat.min_self]

/-- Higher score wins. Equal scores prefer lower IDs. -/
def byScore (score : Nat → Int) (a b : Nat) : Bool :=
  decide (score b < score a ∨ (score a = score b ∧ a < b))

theorem bucket_loss :
    wins (byScore Int.ofNat) [0, 1] 1 1 = true ∧
    forwarded (byScore (fun i => Int.ofNat (i / 2))) (fun _ => 0) [0, 1] 1 = [0] := by
  decide

#print axioms survives
#print axioms preserve
#print axioms bucket_loss
end Selection
