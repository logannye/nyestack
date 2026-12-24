/-! Distributed truncation on one immutable sequence in final rank order.
A fixed shard function partitions positions. No assumption on shard sizes is needed. -/
namespace NyeStack.Truncation
set_option genInjectivity false
variable {X : Type}

def prefixOf : Nat → List X → List X
  | 0, _ => []
  | _+1, [] => []
  | k+1, x :: xs => x :: prefixOf k xs

def remaining (budget : Nat → Nat) (j i : Nat) :=
  if i = j then (budget i).pred else budget i

def route (owner : X → Nat) (budget : Nat → Nat) : List X → List X
  | [] => []
  | x :: xs =>
    if budget (owner x) = 0 then route owner budget xs
    else x :: route owner (remaining budget (owner x)) xs

def localRows (owner : X → Nat) (i : Nat) : List X → List X
  | [] => []
  | x :: xs =>
    if i = owner x then x :: localRows owner i xs else localRows owner i xs

theorem noneLocal (owner : X → Nat) (i : Nat) (xs : List X) (budget : Nat → Nat)
    (z : budget i = 0) : localRows owner i (route owner budget xs) = [] := by
  induction xs generalizing budget with
  | nil => rfl
  | cons x xs ih =>
    rw [route]
    split
    · exact ih _ z
    · rename_i h
      rw [localRows]
      split
      · rename_i e
        exact (h (e ▸ z)).elim
      · rename_i ne
        apply ih
        unfold remaining
        split
        · contradiction
        · exact z

theorem exactLocal (owner : X → Nat) (i : Nat) (xs : List X) (budget : Nat → Nat) :
    localRows owner i (route owner budget xs) = prefixOf (budget i) (localRows owner i xs) := by
  induction xs generalizing budget with
  | nil => cases budget i <;> rfl
  | cons x xs ih =>
    rw [route,localRows]
    split
    · rename_i z
      split
      · rename_i e
        have h : budget i = 0 := e.symm ▸ z
        rw [h]
        exact noneLocal owner i xs budget h
      · exact ih budget
    · rename_i h
      rw [localRows,ih]
      unfold remaining
      split
      · rename_i e
        cases t : budget i with
        | zero => exact (h (e ▸ t)).elim
        | succ k => rfl
      · rfl

theorem preserve (owner : X → Nat) (xs : List X) (k : Nat) (budget : Nat → Nat)
    (enough : ∀ i, k ≤ budget i) :
    prefixOf k (route owner budget xs) = prefixOf k xs := by
  induction xs generalizing k budget with
  | nil => cases k <;> rfl
  | cons x xs ih =>
    cases k with
    | zero => rfl
    | succ k =>
      rw [route]
      split
      · rename_i z
        exact (Nat.not_succ_le_zero k (z ▸ enough (owner x))).elim
      · rw [prefixOf,prefixOf]
        apply congrArg (List.cons x)
        apply ih
        intro i
        have t := enough i
        unfold remaining
        split
        · exact Nat.pred_le_pred t
        · exact Nat.le_of_succ_le t

theorem distributed (owner : X → Nat) (xs : List X) (k : Nat) :
    ∃ merged, (∀ i, localRows owner i merged = prefixOf k (localRows owner i xs)) ∧
      prefixOf k merged = prefixOf k xs :=
  ⟨route owner (fun _ => k) xs,fun i => exactLocal owner i xs _,
    preserve owner xs k _ (fun _ => Nat.le_refl _)⟩

/-- Two scores agree. The global tie-break prefers record 0.
Truncating the reverse arrival order before tie-breaking loses that record. -/
theorem lostTie :
    route (fun _ => 3) (fun _ => 1) [1,0] = [1] ∧
    prefixOf 1 [0,1] ≠ prefixOf 1 (route (fun _ => 3) (fun _ => 1) [1,0]) :=
  ⟨rfl,fun h => Nat.noConfusion (List.cons.inj h).1⟩

end NyeStack.Truncation
