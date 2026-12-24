/-! Capacity in bytes, including the retained reservation for each live slot. -/
namespace NyeStack.Budget
set_option genInjectivity false

structure Slot where
  live : Nat
  held : Nat
  within : live ≤ held

def sum (size : Slot → Nat) : List Slot → Nat
  | [] => 0
  | a :: xs => size a + sum size xs

theorem accounted (xs : List Slot) : sum Slot.live xs ≤ sum Slot.held xs := by
  induction xs with
  | nil => exact Nat.le_refl _
  | cons a _ ih => exact Nat.add_le_add a.within ih

inductive Remove (a : Slot) : List Slot → List Slot → Prop where
  | first {xs} : Remove a (a :: xs) xs
  | next {b xs ys} : Remove a xs ys → Remove a (b :: xs) (b :: ys)

theorem released (size : Slot → Nat) {a : Slot} {xs ys : List Slot} (r : Remove a xs ys) :
    sum size xs = size a + sum size ys := by
  induction r with
  | first => rfl
  | @next b xs ys _ ih =>
    change size b + sum size xs = size a + (size b + sum size ys)
    rw [ih,← Nat.add_assoc,Nat.add_comm (size b) (size a),Nat.add_assoc]

inductive Current (cap : Nat) : List Slot → Prop where
  | empty : Current cap []
  | admit {a xs} : Current cap xs → a.held + sum Slot.held xs ≤ cap → Current cap (a :: xs)
  | release {a xs ys} : Current cap xs → Remove a xs ys → Current cap ys

theorem limit {cap : Nat} {xs : List Slot} (work : Current cap xs) : sum Slot.held xs ≤ cap := by
  induction work with
  | empty => exact Nat.zero_le _
  | admit _ ok _ => exact ok
  | release _ r ih =>
    rw [released _ r] at ih
    exact Nat.le_trans (Nat.le_add_left _ _) ih

theorem capLive {cap : Nat} {xs : List Slot} (work : Current cap xs) :
    sum Slot.live xs ≤ cap :=
  Nat.le_trans (accounted xs) (limit work)

def decoded : Slot := ⟨8,9,by decide⟩
def tail : Slot := ⟨1,2,by decide⟩

theorem returnFirst : Current 11 [tail] :=
  .release (.admit (.admit .empty (by decide)) (by decide))
    (.next (Remove.first (a := decoded)))

theorem queueLength :
    [decoded,decoded].length ≤ 2 ∧ ¬Current 11 [decoded,decoded] :=
  ⟨by decide,fun h => Nat.not_lt_of_ge (capLive h) (by decide)⟩

end NyeStack.Budget
