import Weighted
/-!
A token carries an exact weight and two nonnegative contributions
for one gradient coordinate on a common grid. The signed numerator
is the first total minus the second. Normalize once after summing.
-/
namespace NyeStack.Gradient
set_option genInjectivity false
open Weighted

abbrev Token := (Nat × Nat) × Nat
abbrev Batch := List Token
abbrev Ranks := List Batch

def together : Ranks → Batch
  | [] => []
  | r :: rs => r ++ together rs

def reduce (f : Nat × Nat → Nat) : Ranks → Nat
  | [] => 0
  | r :: rs => integral f r + reduce f rs

theorem plus (f : Nat × Nat → Nat) (xs ys : Batch) :
    integral f (xs ++ ys) = integral f xs + integral f ys := by
  induction xs with
  | nil => exact (Nat.zero_add _).symm
  | cons r xs ih =>
    obtain ⟨a,w⟩ := r
    change w*f a + integral f (xs ++ ys) = w*f a + integral f xs + integral f ys
    rw [ih,Nat.add_assoc]

theorem combine (f : Nat × Nat → Nat) (rs : Ranks) :
    reduce f rs = integral f (together rs) := by
  induction rs with
  | nil => rfl
  | cons r rs ih =>
    change integral f r + reduce f rs = integral f (r ++ together rs)
    rw [plus,ih]

theorem reorder (f : Nat × Nat → Nat) (xs ys : Batch) (p : List.Perm xs ys) :
    integral f xs = integral f ys := by
  induction p with
  | nil => rfl
  | cons r _ ih =>
    obtain ⟨a,w⟩ := r
    exact congrArg (fun z => w*f a + z) ih
  | swap a b rest =>
    obtain ⟨x,u⟩ := a
    obtain ⟨y,v⟩ := b
    change v*f y + (u*f x + integral f rest) = u*f x + (v*f y + integral f rest)
    rw [← Nat.add_assoc,Nat.add_comm (v * _),Nat.add_assoc]
  | trans _ _ ih hg => exact ih.trans hg

def mean (rs : Ranks) := (reduce Prod.fst rs,reduce Prod.snd rs,reduce (fun _ => 1) rs)

theorem repartition (xs ys : Ranks) (p : List.Perm (together xs) (together ys))
    (h : 0 < mass (together xs)) :
    mean xs = mean ys ∧ 0 < (mean ys).2.2 := by
  have same (f : Nat × Nat → Nat) : reduce f xs = reduce f ys :=
    (combine f xs).trans ((reorder _ _ _ p).trans (combine f ys).symm)
  unfold mean
  rw [same Prod.fst,same Prod.snd,same (fun _ => 1)]
  constructor
  · rfl
  · change 0 < reduce (fun _ => 1) ys
    rw [← same,combine]
    exact h

def averageOfTwo (a b : Batch) :=
  let d := mass a
  let e := mass b
  let top := fun f => integral f a * e + integral f b * d
  (top Prod.fst,top Prod.snd,2*d*e)
def up : Token := ((2,0),1)
def down : Token := ((0,1),1)

theorem reversed :
    mean [[up],[down,down,down]] = (2,3,4) ∧
    averageOfTwo [up] [down,down,down] = (6,3,6) ∧
    averageOfTwo [up,down] [down,down] = (4,6,8) ∧
    mean [[up,down],[down,down]] = (2,3,4) := ⟨rfl,rfl,rfl,rfl⟩

end NyeStack.Gradient
