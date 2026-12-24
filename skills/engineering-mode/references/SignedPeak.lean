/-!
A signed step (u,d) means u − d. Store total positive and negative
increments and the peak translated up by total negative increments.
A prefix followed by its suffix has padded height up(prefix)+down(suffix).
All representations of every finite sequence of integers are allowed.
-/
namespace NyeStack.SignedPeak
set_option genInjectivity false

abbrev Step := Nat × Nat

def high (x y : Nat) := if x ≤ y then y else x

theorem left (x y : Nat) : x ≤ high x y := by
  unfold high
  split
  · assumption
  · exact Nat.le_refl _

theorem right (x y : Nat) : y ≤ high x y := by
  unfold high
  split
  · exact Nat.le_refl _
  · rename_i e
    exact Nat.le_of_not_lt (fun h => e (Nat.le_of_lt h))

theorem below (x y b : Nat) : high x y ≤ b ↔ x ≤ b ∧ y ≤ b := by
  constructor
  · intro h
    exact ⟨Nat.le_trans (left _ _) h,Nat.le_trans (right _ _) h⟩
  · intro h
    unfold high
    split
    · exact h.2
    · exact h.1

theorem slide (x y z : Nat) : high x y + z = high (x+z) (y+z) := by
  apply Nat.le_antisymm
  · unfold high
    split
    · exact right _ _
    · exact left _ _
  · exact (below _ _ _).mpr ⟨Nat.add_le_add_right (left x y) z,Nat.add_le_add_right (right x y) z⟩

theorem front (x y z : Nat) : x + high y z = high (x+y) (x+z) := by
  rw [Nat.add_comm,slide,Nat.add_comm y x,Nat.add_comm z x]

theorem assoc (x y z : Nat) : high (high x y) z = high x (high y z) := by
  apply Nat.le_antisymm
  · apply (below _ _ _).mpr
    exact ⟨(below _ _ _).mpr ⟨left _ _,Nat.le_trans (left _ _) (right _ _)⟩,
      Nat.le_trans (right _ _) (right _ _)⟩
  · apply (below _ _ _).mpr
    exact ⟨Nat.le_trans (left _ _) (left _ _),
      (below _ _ _).mpr ⟨Nat.le_trans (right _ _) (left _ _),right _ _⟩⟩

structure Report where
  up : Nat
  down : Nat
  padded : Nat

def scan : List Step → Report
  | [] => ⟨0,0,0⟩
  | (u,d)::xs =>
    let r := scan xs
    ⟨u+r.up,d+r.down,high (d+r.down) (u+r.padded)⟩

def join (x y : Report) : Report :=
  ⟨x.up+y.up,x.down+y.down,high (x.padded+y.down) (x.up+y.padded)⟩

theorem emptyPrefix (xs : List Step) : (scan xs).down ≤ (scan xs).padded := by
  cases xs with
  | nil => exact Nat.le_refl _
  | cons _ _ => exact left _ _

theorem append (xs ys : List Step) : scan (xs ++ ys) = join (scan xs) (scan ys) := by
  induction xs with
  | nil =>
    change scan ys = ⟨0+_,0+_,high (0+_) (0+_)⟩
    rw [Nat.zero_add,Nat.zero_add,Nat.zero_add]
    have e : high (scan ys).down (scan ys).padded = (scan ys).padded :=
      Nat.le_antisymm ((below _ _ _).mpr ⟨emptyPrefix _,Nat.le_refl _⟩) (right _ _)
    rw [e]
  | cons a xs ih =>
    obtain ⟨u,d⟩ := a
    change scan ((u,d)::(xs ++ ys)) = join (scan ((u,d)::xs)) (scan ys)
    rw [scan,scan,ih]
    unfold join
    dsimp only
    rw [slide,assoc,front,Nat.add_assoc u,Nat.add_assoc d,Nat.add_assoc u,Nat.add_assoc u]

theorem covers (xs ys : List Step) :
    (scan xs).up + (scan ys).down ≤ (scan (xs ++ ys)).padded := by
  rw [append]
  exact Nat.le_trans (Nat.add_le_add_left (emptyPrefix ys) _) (right _ _)

theorem selects (x y : Nat) : high x y = y ∨ high x y = x := by
  unfold high
  split
  · exact Or.inl rfl
  · exact Or.inr rfl

theorem attained (xs : List Step) :
    ∃ a b, xs = a ++ b ∧ (scan xs).padded = (scan a).up + (scan b).down := by
  induction xs with
  | nil => exact ⟨[],[],rfl,rfl⟩
  | cons a xs ih =>
    obtain ⟨u,d⟩ := a
    obtain ⟨s,t,eq,peak⟩ := ih
    change ∃ a b, (u,d)::xs = a ++ b ∧
      high (d + (scan xs).down) (u + (scan xs).padded) = (scan a).up + (scan b).down
    cases selects (d + (scan xs).down) (u + (scan xs).padded) with
    | inl e =>
      refine ⟨(u,d)::s,t,congrArg (List.cons (u,d)) eq,?_⟩
      exact e.trans ((congrArg (Nat.add u) peak).trans (Nat.add_assoc _ _ _).symm)
    | inr e => exact ⟨[],(u,d)::xs,rfl,e.trans (Nat.zero_add _).symm⟩

def Safe (x : Report) (cap : Nat) := x.padded ≤ cap + x.down

theorem criterion (xs : List Step) (cap : Nat) :
    Safe (scan xs) cap ↔
    ∀ a b, xs = a ++ b → (scan a).up + (scan b).down ≤ cap + (scan xs).down := by
  constructor
  · intro h a b e
    cases e
    exact Nat.le_trans (covers _ _) h
  · intro h
    obtain ⟨a,b,e,p⟩ := attained xs
    unfold Safe
    rw [p]
    exact h a b e

theorem blocks (xs ys : List Step) (cap : Nat) :
    Safe (join (scan xs) (scan ys)) cap ↔
    ∀ a b, xs ++ ys = a ++ b → (scan a).up + (scan b).down ≤ cap + (scan (xs ++ ys)).down := by
  rw [← append]
  exact criterion _ _

theorem crossing :
    Safe (scan [(2,0)]) 3 ∧ ¬Safe (join (scan [(2,0)]) (scan [(2,0)])) 3 :=
  ⟨show 2 ≤ 3 by decide,show ¬4 ≤ 3 by decide⟩

theorem orderMatters :
    Safe (scan [(0,3),(4,0)]) 1 ∧ ¬Safe (scan [(4,0),(0,3)]) 1 :=
  ⟨Nat.le_refl 4,show ¬7 ≤ 4 by decide⟩

end NyeStack.SignedPeak
