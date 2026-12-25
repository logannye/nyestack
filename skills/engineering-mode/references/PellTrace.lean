import Lifts
import Transit
/-!
No rounded square roots are needed. A recurrence flips the signed
unit norm. It preserves reduced form and strictly increases the
denominator, so repeated display of one fraction cannot pass.
-/
namespace NyeStack.PellTrace
set_option genInjectivity false
open Residue CommonFactor
def next (p q : Nat) := (p+q+q,p+q)
def pair : Nat → Nat × Nat
  | 0 => (1,1)
  | n+1 => next (pair n).1 (pair n).2
def twice (q : Nat) := q*q+q*q
def Norm (p q : Nat) := p*p+1 = twice q ∨ twice q+1 = p*p
def Good (p q : Nat) := (0 < p ∧ 0 < q) ∧ Norm p q ∧ Coprime p q
variable {p q : Nat}

theorem balance (p q : Nat) :
    (p+q+q)*(p+q+q) + p*p = twice (p+q) + twice q := by
  unfold twice
  have swapEnd (a b c : Nat) : a+b+c = a+c+b := by
    rw [Nat.add_assoc,Nat.add_comm b,Nat.add_assoc]
  have w (a b c d e : Nat) :
      a+(b+d)+c+e = a+(e+b+c)+d := by
    rw [swapEnd _ c e,Nat.add_assoc a (b+d),swapEnd b d e,
      Nat.add_comm b e,← Nat.add_assoc,swapEnd _ d c,Nat.add_assoc a (e+b)]
  have t := w ((p+q)*(p+q)) (p*q) (q*(p+q)) (q*q) (p*p)
  rw [← distribute p q q,← Nat.mul_add p p q,← distribute p q (p+q)] at t
  rw [distribute (p+q) q (p+q+q),Nat.mul_add (p+q) (p+q) q,Nat.mul_add q (p+q) q,
    ← Nat.add_assoc _ (q*(p+q)),swapEnd _ (q*q) (p*p),t,Nat.add_assoc _ (q*q)]

theorem flips (p q : Nat) :
    (p*p+1 = twice q → twice (p+q)+1 = (p+q+q)*(p+q+q)) ∧
    (twice q+1 = p*p → (p+q+q)*(p+q+q)+1 = twice (p+q)) := by
  have e := balance p q
  constructor
  · intro z
    rw [← z,Nat.add_comm (p*p),← Nat.add_assoc] at e
    exact Transit.cancel _ _ _ e.symm
  · intro z
    rw [← z,Nat.add_comm (twice q),← Nat.add_assoc] at e
    exact Transit.cancel _ _ _ e

theorem preserve (h : Good p q) : Good (p+q+q) (p+q) := by
  obtain ⟨⟨u,v⟩,w,c⟩ := h
  have l := Nat.lt_of_lt_of_le u (Nat.le_add_right p q)
  refine ⟨⟨Nat.lt_of_lt_of_le l (Nat.le_add_right _ _),l⟩,?_,?_⟩
  · rcases w with a|a
    · exact .inr ((flips p q).1 a)
    · exact .inl ((flips p q).2 a)
  · intro t a b
    have dq := cut b a
    rw [Nat.add_comm] at b
    exact c _ (cut dq b) dq

theorem all (n : Nat) : Good (pair n).1 (pair n).2 := by
  induction n with
  | zero => exact ⟨⟨Nat.zero_lt_succ _,Nat.zero_lt_succ _⟩,.inl rfl,fun _ v _ => Lifts.only v⟩
  | succ n ih => exact preserve ih

theorem grows (n : Nat) : (pair n).2 < (pair (n+1)).2 :=
  Nat.lt_add_of_pos_left (all n).1.1

theorem strict (m n : Nat) (h : m < n) : (pair m).2 < (pair n).2 := by
  induction n with
  | zero => exact False.elim (Nat.not_lt_zero _ h)
  | succ n ih =>
    cases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ h) with
    | inl e => rw [e]; exact grows _
    | inr l => exact Nat.lt_trans (ih l) (grows _)

theorem trace (n : Nat) :
    Norm (pair n).1 (pair n).2 ∧ Coprime (pair n).1 (pair n).2 ∧
    0 < (pair n).2 ∧ (pair n).2 < (pair (n+1)).2 :=
  ⟨(all n).2.1,(all n).2.2,(all n).1.2,grows n⟩

theorem multiples (k : Nat) (h : 1 < k) :
    1 < k ∧ k*1 = 1*k ∧ ¬Coprime k k :=
  ⟨h,(Nat.mul_one _).trans (Nat.one_mul _).symm,
    fun c => Nat.ne_of_lt h (c k (self _) (self _)).symm⟩

end NyeStack.PellTrace
