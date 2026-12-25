import Weighted

/-!
A congruence witness consists of two nonnegative carries. This
presentation supports addition, multiplication and cancellation of
a common summand without integer subtraction or an unchecked cast.
-/
namespace NyeStack.Residue
set_option genInjectivity false
open Weighted

def Divides (m a : Nat) := ∃ k, a = m*k
def Same (m a b : Nat) := ∃ i j, a + m*i = b + m*j

theorem distribute (a b c : Nat) : (a+b)*c = a*c + b*c := by
  rw [Nat.mul_comm,Nat.mul_add,Nat.mul_comm c a,Nat.mul_comm c b]

theorem swap (a b c : Nat) : a*b*c = a*c*b := by
  rw [regroup,Nat.mul_comm b c,regroup]

theorem cross (a b c d : Nat) : a+b+(c+d) = a+c+(b+d) := by
  rw [Nat.add_assoc,← Nat.add_assoc b,Nat.add_comm b c,Nat.add_assoc c,Nat.add_assoc]

theorem times (a b c d : Nat) : a*b*(c*d) = a*c*(b*d) := by
  rw [regroup,← regroup b,Nat.mul_comm b c,regroup c,regroup]

theorem cancel (a b c : Nat) (h : a+b = a+c) : b=c := by
  induction a with
  | zero => rw [Nat.zero_add,Nat.zero_add] at h; exact h
  | succ a ih =>
    rw [Nat.succ_add,Nat.succ_add] at h
    exact ih (Nat.succ.inj h)

variable {m a b c d : Nat}

theorem refl (m a : Nat) : Same m a a := ⟨0,0,rfl⟩
theorem flip (h : Same m a b) : Same m b a := by
  obtain ⟨i,j,p⟩ := h
  exact ⟨j,i,p.symm⟩

theorem chain (h : Same m a b) (q : Same m b c) : Same m a c := by
  obtain ⟨i,j,p⟩ := h
  obtain ⟨u,v,t⟩ := q
  refine ⟨i+u,v+j,?_⟩
  rw [Nat.mul_add,Nat.mul_add,← Nat.add_assoc,← Nat.add_assoc,p,Nat.add_assoc,
    Nat.add_comm (m*j),← Nat.add_assoc,t]

theorem add (h : Same m a b) (q : Same m c d) : Same m (a+c) (b+d) := by
  obtain ⟨i,j,p⟩ := h
  obtain ⟨u,v,t⟩ := q
  refine ⟨i+u,j+v,?_⟩
  rw [Nat.mul_add,Nat.mul_add,cross,cross b,p,t]

theorem left (h : Same m (c+a) (c+b)) : Same m a b := by
  obtain ⟨i,j,p⟩ := h
  rw [Nat.add_assoc,Nat.add_assoc] at p
  exact ⟨i,j,cancel _ _ _ p⟩

theorem scale (k : Nat) (h : Same m a b) : Same m (a*k) (b*k) := by
  obtain ⟨i,j,p⟩ := h
  have z : (a+m*i)*k = (b+m*j)*k := congrArg (· * k) p
  rw [distribute,distribute,regroup m,regroup m] at z
  exact ⟨i*k,j*k,z⟩

theorem byLeft (k : Nat) (h : Same m a b) : Same m (k*a) (k*b) := by
  rw [Nat.mul_comm k a,Nat.mul_comm k b]
  exact scale k h

theorem mul (h : Same m a b) (q : Same m c d) : Same m (a*c) (b*d) :=
  chain (scale _ h) (byLeft _ q)

theorem fromEq (m : Nat) (h : a = b) : Same m a b := by rw [h]; exact refl _ _

theorem multiple (m k : Nat) : Same m (m*k) 0 :=
  ⟨0,k,(Nat.zero_add _).symm⟩

theorem drop (m a k : Nat) : Same m (a + m*k) a := ⟨0,k,rfl⟩

theorem restrict (h : Divides d m) (p : Same m a b) : Same d a b := by
  obtain ⟨k,rfl⟩ := h
  obtain ⟨i,j,z⟩ := p
  rw [regroup,regroup] at z
  exact ⟨k*i,k*j,z⟩

theorem dvdZero (h : Divides m a) : Same m a 0 := by
  obtain ⟨k,rfl⟩ := h
  exact multiple _ _

theorem zeroDvd (h : Same m a 0) : Divides m a := by
  obtain ⟨i,j,t⟩ := h
  rw [Nat.zero_add,Nat.add_comm] at t
  cases Nat.le_total i j with
  | inl l =>
    obtain ⟨k,hk⟩ := Nat.le.dest l
    rw [← hk,Nat.mul_add] at t
    exact ⟨k,cancel _ _ _ t⟩
  | inr l =>
    have z : m*i + a ≤ m*i := Nat.le_trans (Nat.le_of_eq t) (Nat.mul_le_mul_left _ l)
    have az : a = 0 := Nat.eq_zero_of_le_zero (Nat.le_of_not_lt (fun p =>
      Nat.not_lt_of_le z (Nat.add_lt_add_left p (m*i))))
    exact ⟨0,az⟩

theorem unique (u : a < m) (v : b < m) (h : Same m a b) : a = b := by
  obtain ⟨i,j,z⟩ := h
  have small (x k l : Nat) (bnd : x < m) (lt : k < l) : x+m*k < m*l :=
    Nat.lt_of_lt_of_le ((Nat.add_comm x _).symm ▸ Nat.add_lt_add_left bnd (m*k))
      (by rw [← Nat.mul_succ]; exact Nat.mul_le_mul_left _ lt)
  cases Nat.lt_or_ge i j with
  | inl l =>
    exact False.elim (Nat.not_lt_of_le ((Nat.le_of_eq z.symm))
      (Nat.lt_of_lt_of_le (small a i j u l) (Nat.le_add_left _ _)))
  | inr l =>
    cases Nat.eq_or_lt_of_le l with
    | inl e =>
      cases e
      rw [Nat.add_comm a,Nat.add_comm b] at z
      exact cancel _ _ _ z
    | inr r =>
      exact False.elim (Nat.not_lt_of_le (Nat.le_of_eq z)
        (Nat.lt_of_lt_of_le (small b j i v r) (Nat.le_add_left _ _)))

def digit (m r : Nat) := if r+1 = m then 0 else r+1

def residue (m : Nat) : Nat → Nat
  | 0 => 0
  | i+1 => digit m (residue m i)

theorem step (m n : Nat) : residue m (n+1) = digit m (residue m n) := rfl

theorem division (p : 0 < m) (n : Nat) :
    residue m n < m ∧ ∃ k, n = residue m n + m*k := by
  induction n with
  | zero => exact ⟨p,0,rfl⟩
  | succ n ih =>
    obtain ⟨l,k,e⟩ := ih
    have next : n+1 = residue m n + 1 + m*k := by
      rw [Nat.succ_add,← e]
    cases Nat.eq_or_lt_of_le l with
    | inl a =>
      change residue m n + 1 = m at a
      have z : residue m (n+1) = 0 := by
        rw [step]; unfold digit; split
        · rfl
        · rename_i f; exact False.elim (f a)
      rw [z]
      refine ⟨p,k+1,?_⟩
      rw [Nat.zero_add,Nat.mul_succ,Nat.add_comm (m*k),next,a]
    | inr a =>
      have z : residue m (n+1) = residue m n + 1 := by
        rw [step]; unfold digit; split
        · rename_i f; exact False.elim (Nat.ne_of_lt a f)
        · rfl
      rw [z]
      exact ⟨a,k,next⟩

theorem reduce (p : 0 < m) (n : Nat) : Same m n (residue m n) := by
  obtain ⟨_,k,h⟩ := division p n
  exact ⟨0,k,h⟩

theorem exactly (p : 0 < m) : Same m a b ↔ residue m a = residue m b := by
  constructor
  · intro h
    exact unique (division p a).1 (division p b).1
      (chain (flip (reduce p a)) (chain h (reduce p b)))
  · intro h
    exact chain (reduce p a) (chain (fromEq m h) (flip (reduce p b)))

theorem inductionUp (P : Nat → Prop) (step : ∀ n, (∀ k, k < n → P k) → P n)
    (n : Nat) : P n := by
  suffices ∀ m k, k ≤ m → P k from this n n (Nat.le_refl _)
  intro m
  induction m with
  | zero =>
    intro k h
    cases Nat.eq_zero_of_le_zero h
    exact step 0 (fun i l => False.elim (Nat.not_lt_zero i l))
  | succ m ih =>
    intro k h
    exact step k (fun i l => ih i (Nat.le_of_succ_le_succ (Nat.le_trans l h)))

end NyeStack.Residue
