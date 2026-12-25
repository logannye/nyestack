import Residue
/-! Vertices 0 through n−1. Reading vertex n must recover vertex 0.
Adding the n edge inequalities and closing the path gives the upper
bound. Pairs of bits realize it, with a last zero when n is odd. -/
namespace NyeStack.CyclePacking
set_option genInjectivity false
open Residue

def bit (b : Bool) : Nat := if b then 1 else 0
def tail (f : Nat → Bool) (i : Nat) := f (i+1)
def weight (f : Nat → Bool) : Nat → Nat
  | 0 => 0
  | n+1 => bit (f 0) + weight (tail f) n
termination_by structural n => n
def Path (n : Nat) (f : Nat → Bool) :=
  ∀ i, i < n → bit (f i)+bit (f (i+1)) ≤ 1
def Loop (n : Nat) (f : Nat → Bool) := Path n f ∧ f n = f 0

theorem step (f : Nat → Bool) (n : Nat) :
    weight f (n+1) = bit (f 0) + weight (tail f) n := rfl

theorem boundary (n : Nat) (f : Nat → Bool) (h : Path n f) :
    weight f n + weight f n + bit (f n) ≤ n + bit (f 0) := by
  induction n generalizing f with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    have v := ih (tail f) (fun i l => h _ (Nat.succ_lt_succ l))
    have w := h 0 (Nat.zero_lt_succ _)
    have natSwap := Nat.add_comm
    have s (a b n : Nat) : (a+a)+(n+b) = (n+(a+b))+a := by
      rw [cross,Nat.add_comm a n,Nat.add_assoc,natSwap a (a+b),← Nat.add_assoc]
    rw [step,cross,Nat.add_assoc (bit (f 0)+bit (f 0))]
    apply Nat.le_trans (Nat.add_le_add_left v _)
    rw [s]
    exact Nat.add_le_add_right (Nat.add_le_add_left w n) _

theorem upper (n : Nat) (f : Nat → Bool) (h : Loop n f) : weight f n + weight f n ≤ n := by
  have z := boundary n f h.1
  rw [h.2] at z
  exact Nat.le_of_not_lt (fun lt => Nat.not_le_of_lt (Nat.add_lt_add_right lt _) z)

def pair (f : Nat → Bool) : Nat → Bool
  | 0 => true
  | 1 => false
  | i+2 => f i

theorem prepend (n : Nat) (f : Nat → Bool) (h : Path n f) :
    Path (n+2) (pair f) := by
  intro i l
  cases i with
  | zero => exact Nat.le_refl _
  | succ i =>
    cases i with
    | zero =>
      change 0+bit (f 0) ≤ 1
      cases f 0 <;> decide
    | succ i => exact h i (Nat.lt_of_succ_lt_succ (Nat.lt_of_succ_lt_succ l))

def choose (r : Nat) : Nat → Nat → Bool
  | 0 => fun i => decide (i=r)
  | k+1 => pair (choose r k)

theorem build (k r : Nat) (q : r ≤ 1) :
    Path (r+(k+k)) (choose r k) ∧ choose r k (r+(k+k)) = true ∧
    weight (choose r k) (r+(k+k)) = k := by
  induction k with
  | zero =>
    cases Nat.eq_or_lt_of_le q with
    | inl e =>
      rw [e]
      refine ⟨?_,rfl,rfl⟩
      intro i l
      have z := Nat.eq_zero_of_le_zero (Nat.le_of_lt_succ l)
      rw [z]
      exact Nat.le_refl _
    | inr l =>
      rw [Nat.eq_zero_of_le_zero (Nat.le_of_lt_succ l)]
      exact ⟨fun i v => False.elim (Nat.not_lt_zero i v),rfl,rfl⟩
  | succ k ih =>
    have t : r+(k+1+(k+1)) = r+(k+k)+2 := by rw [Nat.succ_add]; rfl
    rw [t]
    refine ⟨prepend _ _ ih.1,ih.2.1,?_⟩
    rw [step,step]
    change 1+(0+weight (choose r k) (r+(k+k))) = k+1
    rw [Nat.zero_add,ih.2.2,Nat.add_comm]

def Best (n k : Nat) :=
  (∃ f, Loop n f ∧ weight f n=k) ∧ (∀ f, Loop n f → weight f n ≤ k)

theorem optimum (n k r : Nat) (h : 3 ≤ n) (e : n = r+(k+k)) (q : r ≤ 1) : Best n k := by
  have p : choose r k 0 = true := by
    cases k with
    | zero =>
      rw [e,Nat.add_zero] at h
      exact False.elim ((by decide : ¬3 ≤ 1) (Nat.le_trans h q))
    | succ k => rfl
  obtain ⟨l,a,c⟩ := build k r q
  rw [e]
  refine ⟨⟨_,⟨l,a.trans p.symm⟩,c⟩,?_⟩
  intro f v
  have u := Nat.le_trans (upper _ _ v) (Nat.add_le_add_right q _)
  rw [Nat.add_comm 1] at u
  apply Nat.le_of_not_lt
  intro b
  have z := Nat.le_trans (Nat.add_le_add b b) u
  rw [Nat.succ_add] at z
  exact Nat.not_succ_le_self _ z

theorem every (n : Nat) (h : 3 ≤ n) : ∃ k r, r ≤ 1 ∧ n = r+(k+k) ∧ Best n k := by
  obtain ⟨l,k,e⟩ := division (by decide : 0 < 2) n
  rw [Nat.mul_comm 2,Nat.mul_succ,Nat.mul_one] at e
  exact ⟨_,_,Nat.le_of_lt_succ l,e,optimum _ _ _ h e (Nat.le_of_lt_succ l)⟩

theorem closing (k : Nat) (f : Nat → Bool) (a : f 0 = true) (b : f (k+k) = true) :
    ¬ Loop (k+k+1) f := by
  intro bad
  have w := bad.1 _ (Nat.lt_succ_self (k+k))
  rw [bad.2,a,b] at w
  exact (by decide : ¬2 ≤ 1) w

end NyeStack.CyclePacking
