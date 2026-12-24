import Weighted

/-!
All quantities share a positive denominator at each index. The
denominator may change with the index. The comparison constant must
work for the entire family. A four-power gap admits both behaviors.
-/
namespace NyeStack.UniformRate
set_option genInjectivity false
open Weighted
variable {I : Type}

def Bound (u c d : I → Nat) :=
  ∃ k, ∀ i, u i * d i ≤ k * (c i * c i)

theorem change (u c v d : I → Nat) (k : Nat) (h : ∀ i, c i ≤ k*v i)
    (b : Bound u c d) : Bound u v d := by
  obtain ⟨m,f⟩ := b
  refine ⟨m*(k*k),?_⟩
  intro i
  apply Nat.le_trans (f i)
  rw [regroup m]
  apply Nat.mul_le_mul_left
  have sq (x : Nat) : k*k*(x*x) = k*x*(k*x) := by
    calc
      _ = k * (k * (x*x)) := regroup _ _ _
      _ = k * (k*x*x) := congrArg (k * ·) (regroup k x x).symm
      _ = k * (x*k*x) := congrArg (fun t => k*(t*x)) (Nat.mul_comm k x)
      _ = k * (x*(k*x)) := congrArg (k * ·) (regroup x k x)
      _ = _ := (regroup k x (k*x)).symm
  rw [sq]
  exact Nat.mul_le_mul (h i) (h i)

theorem comparable (u c v d : I → Nat) (k : Nat)
    (_den : ∀ i, 0 < d i) (_pos : ∀ i, 0 < v i)
    (p : ∀ i, v i ≤ c i) (q : ∀ i, c i ≤ k*v i) :
    Bound u v d ↔ Bound u c d :=
  ⟨change _ _ _ _ 1 (fun i => by rw [Nat.one_mul]; exact p i),change _ _ _ _ k q⟩

def scale (i : Nat) := i+1
def norm (i : Nat) := (scale i)^6
def den (i : Nat) := norm i * norm i
def fast (i : Nat) := (scale i)^4
def slow (_ : Nat) := 1

theorem positive (i : Nat) : 0 < den i :=
  Nat.mul_pos (Nat.pow_pos (Nat.zero_lt_succ _)) (Nat.pow_pos (Nat.zero_lt_succ _))

theorem allowed (i : Nat) :
    fast i * (scale i)^2 ≤ norm i ∧ slow i * (scale i)^2 ≤ norm i := by
  have exactRate : fast i * (scale i)^2 = norm i := by
    unfold norm fast
    rw [Nat.pow_succ _ 5,Nat.pow_succ _ 4,regroup]
    rw [Nat.pow_succ _ 1,show scale i ^ 1 = scale i from Nat.one_mul _]
  rw [← exactRate]
  exact ⟨Nat.le_refl _,Nat.mul_le_mul_right _ (Nat.pow_pos (Nat.zero_lt_succ _))⟩

theorem divergence : ¬Bound fast norm den := by
  rintro ⟨k,h⟩
  have top : fast k ≤ k := Nat.le_of_mul_le_mul_right (h k) (positive k)
  have low : k+1 ≤ fast k := by
    unfold fast
    rw [Nat.pow_succ _ 3]
    exact Nat.le_mul_of_pos_left _ (Nat.pow_pos (Nat.zero_lt_succ _))
  exact Nat.not_lt_of_le top low

theorem gap :
    (∀ i, fast i * (scale i)^2 ≤ norm i ∧ slow i * (scale i)^2 ≤ norm i) ∧
    ¬Bound fast norm den ∧ Bound slow norm den :=
  ⟨allowed,divergence,1,fun _ => Nat.le_refl _⟩

end NyeStack.UniformRate
