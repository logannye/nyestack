import Residue
/-!
Twice the least residue summed over a half-open interval. The proof
tracks the boundary term exactly, including the rollover at a full
period. All expressions are equalities of natural numbers.
-/
namespace NyeStack.BlockError
set_option genInjectivity false
open Residue

def twice (q : Nat) : Nat → Nat
  | 0 => 0
  | n+1 => twice q n + (residue q n + residue q n)

theorem sumStep (q n : Nat) :
    twice q (n+1) = twice q n + (residue q n + residue q n) := rfl

theorem squareStep (r : Nat) : (r+1)*(r+1) = r*r + (r+r+1) := by
  rw [Nat.mul_succ,distribute,Nat.one_mul,Nat.add_assoc,Nat.add_assoc]

theorem raw (q n : Nat) :
    twice q n + n + residue q n * q = q*n + residue q n * residue q n := by
  induction n with
  | zero =>
    change 0+0+0*q = q*0+0*0
    rw [Nat.zero_mul]
    rfl
  | succ n ih =>
    let r := residue q n
    have t := congrArg (fun z => z + (r+r+1+q)) ih
    have u : twice q (n+1) + (n+1) + (r+1)*q = q*(n+1) + (r+1)*(r+1) := by
      rw [sumStep,cross (twice q n),distribute r,Nat.one_mul,cross,
        Nat.mul_succ q n,squareStep,cross (q*n),Nat.add_comm q (r+r+1)]
      exact t
    rw [step]
    change _ + digit q r * q = _ + digit q r * digit q r
    unfold digit
    split
    · rename_i h
      rw [h] at u
      rw [Nat.zero_mul,Nat.zero_mul,Nat.add_zero,Nat.add_zero]
      rw [Nat.add_comm _ (q*q),Nat.add_comm (q*_) (q*q)] at u
      exact cancel _ _ _ u
    · exact u

theorem gap (q n a b : Nat) (r : residue q n = a) (e : a+b=q) :
    twice q n + n + a*b = q*n := by
  have h := raw q n
  rw [r,show a*q = a*(a+b) from congrArg (a * ·) e.symm,Nat.mul_add,
    Nat.add_comm (a*a),← Nat.add_assoc,Nat.add_comm _ (a*a),Nat.add_comm (q*n)] at h
  exact cancel _ _ _ h

theorem middle (a b : Nat) (l : a ≤ b) : 4*(a*b) ≤ (a+b)*(a+b) := by
  have h : a*b+a*b ≤ a*a+b*b := by
    obtain ⟨t,h⟩ := Nat.le.dest l
    have rel : a*b = a*a+a*t := (congrArg (a * ·) h.symm).trans (Nat.mul_add _ _ _)
    have g : b*b = a*b+b*t := by
      rw [← h,distribute a t (a+t),Nat.mul_comm t]
    rw [g,← Nat.add_assoc,Nat.add_comm (a*a),Nat.add_assoc (a*b)]
    apply Nat.add_le_add_left
    exact Nat.le_trans (Nat.le_of_eq rel) (Nat.add_le_add_left (Nat.mul_le_mul_right _ l) _)
  have d (x : Nat) : 4*x = (x+x)+(x+x) := by
    rw [show (4:Nat) = 2+2 from rfl,distribute,show 2*x = x+x from by
      rw [Nat.mul_comm,Nat.mul_succ,Nat.mul_one]]
  have e : (a+b)*(a+b) = (a*b+a*b)+(a*a+b*b) := by
    rw [distribute,Nat.mul_add,Nat.mul_add,Nat.mul_comm b a,Nat.add_comm (a*a),cross]
  rw [d,e]
  exact Nat.add_le_add_left h _

theorem sharp (q n : Nat) (_nontrivial : 2 ≤ q) (a b : Nat)
    (r : residue q n = a) (e : a+b=q) :
    twice q n + n + a*b = q*n ∧ 4*(a*b) ≤ q*q := by
  refine ⟨gap _ _ _ _ r e,?_⟩
  rw [← e]
  cases Nat.le_total a b with
  | inl l => exact middle _ _ l
  | inr l =>
    rw [Nat.mul_comm a b,Nat.add_comm a]
    exact middle _ _ l

theorem growing (n : Nat) (p : 0 < n) :
    twice (n+n) n + n + n*n = (n+n)*n ∧ 4*(n*n) ≤ (n+n)*(n+n) := by
  have d : 2 ≤ n+n := Nat.add_le_add p p
  have l : n < n+n := Nat.add_lt_add_left p n
  have q : 0 < n+n := Nat.lt_of_le_of_lt (Nat.zero_le _) l
  have r := unique (division q n).1 l (flip (reduce q n))
  exact sharp _ _ d _ _ r rfl

theorem escapes (k : Nat) : ∃ n, k < n*n ∧ twice (n+n) n + n + n*n = (n+n)*n :=
  ⟨k+1,Nat.le_mul_of_pos_right _ (Nat.zero_lt_succ _),(growing _ (Nat.zero_lt_succ _)).1⟩

end NyeStack.BlockError
