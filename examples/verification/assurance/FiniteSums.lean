import Std

/-! Algebra of the finite sums used by the optimization and enclosure certificates.
    All indices are explicit. No unbounded sum or floating-point reduction occurs. -/
namespace NyeStack.Finite
open Std Lean.Grind
universe u v w
variable {R : Type u} {I : Type v} {J : Type w} [CommRing R]

def sum (xs : List I) (f : I → R) := xs.foldr (fun i a => f i + a) 0

theorem cons (i : I) (xs : List I) (f : I → R) :
    sum (i :: xs) f = f i + sum xs f := rfl

theorem empty (xs : List I) : sum xs (fun _ => (0 : R)) = 0 := by
  induction xs with
  | nil => rfl
  | cons i xs ih => rw [cons,ih]; grind

theorem add (xs : List I) (f g : I → R) :
    sum xs (fun i => f i + g i) = sum xs f + sum xs g := by
  induction xs with
  | nil => simp only [sum,List.foldr_nil]; grind
  | cons i xs ih => rw [cons,ih,cons,cons]; grind

theorem mul (xs : List I) (a : R) (f : I → R) :
    sum xs (fun i => a * f i) = a * sum xs f := by
  induction xs with
  | nil => simp only [sum,List.foldr_nil]; grind
  | cons i xs ih => rw [cons,ih,cons]; grind

theorem swap (xs : List I) (ys : List J) (f : I → J → R) :
    sum xs (fun i => sum ys (f i)) = sum ys (fun j => sum xs (fun i => f i j)) := by
  induction xs with
  | nil => exact (empty ys).symm
  | cons i xs ih =>
    simp only [cons,add,ih]

theorem congrSum {xs : List I} {f g : I → R}
    (e : ∀ i ∈ xs, f i = g i) : sum xs f = sum xs g := by
  induction xs with
  | nil => rfl
  | cons i xs ih =>
    rw [cons,cons,e i (by simp),ih (fun j h => e j (by simp [h]))]

theorem only [DecidableEq I] (xs : List I) (a : I) (f : I → R) (nd : xs.Nodup) :
    sum xs (fun i => if i = a then f i else 0) = if a ∈ xs then f a else 0 := by
  induction xs with
  | nil => simp [sum]
  | cons i xs ih =>
    obtain ⟨absent,rest⟩ := List.nodup_cons.mp nd
    rw [cons,ih rest]
    by_cases h : i = a
    · subst i
      simp only [List.mem_cons,absent,↓reduceIte,true_or]
      grind
    · simp only [List.mem_cons,h,Ne.symm h,↓reduceIte,false_or]
      grind

theorem distinct (n : Nat) : (List.finRange n).Nodup := by
  apply List.pairwise_iff_getElem.mpr
  intro i j hi hj lt e
  have eq := congrArg Fin.val e
  simp [List.getElem_finRange] at eq
  exact (Nat.ne_of_lt lt) eq

section Ordered
variable [LE R] [LT R] [IsLinearOrder R] [OrderedRing R]

theorem mono {xs : List I} {f g : I → R}
    (h : ∀ i ∈ xs, f i ≤ g i) : sum xs f ≤ sum xs g := by
  induction xs with
  | nil => exact IsPreorder.le_refl _
  | cons i xs ih =>
    exact OrderedAdd.add_le_add (h i (by simp)) (ih fun j m => h j (by simp [m]))

theorem nonneg {xs : List I} {f : I → R}
    (h : ∀ i ∈ xs, 0 ≤ f i) : 0 ≤ sum xs f := by
  rw [← empty (R := R) xs]
  exact mono h

variable [LawfulOrderLT R]

theorem positive {xs : List I} {f : I → R} (h : ∀ i ∈ xs, 0 ≤ f i)
    {j : I} (m : j ∈ xs) (a : 0 < f j) : 0 < sum xs f := by
  induction xs with
  | nil => cases m
  | cons i xs ih =>
    have tail : ∀ i ∈ xs, 0 ≤ f i := fun k e => h k (by simp [e])
    rw [cons]
    rcases List.mem_cons.mp m with eq | rest
    · subst i
      have := nonneg tail
      grind
    · have := ih tail rest
      have := h i (by simp)
      grind
end Ordered
end NyeStack.Finite
