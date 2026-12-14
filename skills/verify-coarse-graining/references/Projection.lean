namespace Projection

variable {S B : Type}

def hits (row : S → List S) (goal : S → Bool) (scale : Nat) : Nat → S → Nat
  | 0, x => if goal x then 1 else 0
  | t + 1, x =>
    if goal x then scale ^ (t + 1) else
      ((row x).map (hits row goal scale t)).sum

theorem sumPerm {xs ys : List Nat} (p : xs.Perm ys) : xs.sum = ys.sum := by
  induction p with
  | nil => rfl
  | cons _ _ ih => simp only [List.sum_cons, ih]
  | swap a b l => simp only [List.sum_cons, Nat.add_left_comm a b]
  | trans _ _ a b => exact a.trans b

theorem preserve [DecidableEq B] (row : S → List S) (reduced : B → List B)
    (block : S → B) (goal : S → Bool) (event : B → Bool)
    (mass : ∀ x b, ((row x).map block).count b = (reduced (block x)).count b)
    (membership : ∀ x, goal x = event (block x)) (scale horizon : Nat) (x : S) :
    hits row goal scale horizon x = hits reduced event scale horizon (block x) := by
  induction horizon generalizing x with
  | zero => simp only [hits, membership]
  | succ t ih =>
    have p := (List.perm_iff_count.mpr (mass x)).map (hits reduced event scale t)
    have h := sumPerm p
    rw [List.map_map] at h
    have same : hits row goal scale t = hits reduced event scale t ∘ block := funext ih
    simp only [hits, membership, same, h]

#print axioms preserve

end Projection
