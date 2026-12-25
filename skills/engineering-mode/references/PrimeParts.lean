import Lifts
/-!
Reduction to prime powers with explicit hypotheses for combining
local witnesses. The constructive searches use a bounded residue
decision. All moduli in the decomposition are positive.
-/
namespace NyeStack.PrimeParts
set_option genInjectivity false
open Weighted Residue CommonFactor

variable {p a b d m : Nat}

def Prime (p : Nat) := 1 < p ∧ ∀ t, 1 < t → t < p → ¬Divides t p

theorem either (a m : Nat) (h : 0 < m) : Divides m a ∨ ¬Divides m a := by
  cases Nat.decEq (residue m a) 0 with
  | isTrue z => exact .inl (zeroDvd ((exactly h).mpr z))
  | isFalse n => exact .inr (fun v => n ((exactly h).mp (dvdZero v)))

theorem proper (n k : Nat) :
    (∃ d, 1 < d ∧ d < k ∧ Divides d n) ∨ (∀ d, 1 < d → d < k → ¬Divides d n) := by
  induction k with
  | zero => exact .inr (fun d _ h => False.elim (Nat.not_lt_zero d h))
  | succ k ih =>
    cases ih with
    | inl q =>
      obtain ⟨d,h,l,t⟩ := q
      exact .inl ⟨d,h,Nat.le.step l,t⟩
    | inr f =>
      have more (r : 1 < k → ¬Divides k n) :
          ∀ d, 1 < d → d < k+1 → ¬Divides d n := by
        intro d h l
        cases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ l) with
        | inl e => cases e; exact r h
        | inr s => exact f d h s
      cases Nat.lt_or_ge 1 k with
      | inl lt =>
        cases either n k (Nat.lt_trans (Nat.zero_lt_succ _) lt) with
        | inl v => exact .inl ⟨k,lt,Nat.lt_succ_self _,v⟩
        | inr v => exact .inr (more (fun _ => v))
      | inr ge => exact .inr (more (fun l => False.elim (Nat.not_lt_of_le ge l)))

theorem find (n : Nat) (h : 1 < n) : ∃ p, Prime p ∧ Divides p n := by
  revert h
  apply inductionUp (fun k => 1 < k → ∃ p, Prime p ∧ Divides p k)
  intro k ih h
  cases proper k k with
  | inl z =>
    obtain ⟨d,q,l,v⟩ := z
    obtain ⟨t,g,w⟩ := ih d l q
    exact ⟨t,g,factor w v⟩
  | inr f => exact ⟨k,⟨h,f⟩,self _⟩

theorem pos (hp : Prime p) : 0 < p := Nat.lt_trans (Nat.zero_lt_succ _) hp.1

theorem coprime (hp : Prime p) (h : ¬Divides p a) : Coprime a p := by
  intro d v w
  have l := Lifts.positive w (pos hp)
  cases Nat.eq_or_lt_of_le l.2 with
  | inl eq => exact False.elim (h (eq ▸ v))
  | inr lt =>
    cases Nat.eq_or_lt_of_le (show 1 ≤ d from l.1) with
    | inl z => exact z.symm
    | inr g => exact False.elim (hp.2 _ g lt w)

theorem invert (hp : Prime p) (h : ¬Divides p a) : UnitAt a p :=
  inverse (pos hp) (coprime hp h)

theorem apart (u : UnitAt a p) (h : 1 < p) : ¬Divides p a := by
  intro v
  obtain ⟨k,r⟩ := u
  have a0 := scale k (dvdZero v)
  rw [Nat.zero_mul] at a0
  have z := chain (flip r) a0
  exact Nat.ne_of_lt (Nat.zero_lt_succ _) (unique h (Nat.lt_trans (Nat.zero_lt_succ _) h) z).symm

theorem cancelZero (hp : Prime p) (h : Divides p (a*b)) :
    Divides p a ∨ Divides p b := by
  cases either a p (pos hp) with
  | inl t => exact .inl t
  | inr t =>
    have z : Same p (a*b) (a*0) := dvdZero h
    exact .inr (zeroDvd (remove (invert hp t) z))

theorem strip (hp : Prime p) (n : Nat) (h : 0 < n) :
    ∃ k m, n = p^k*m ∧ 0 < m ∧ ¬Divides p m := by
  revert h
  apply inductionUp (fun t => 0 < t → ∃ k m, t = p^k*m ∧ 0 < m ∧ ¬Divides p m)
  intro t ih q
  cases either t p (pos hp) with
  | inr v => exact ⟨0,t,(Nat.one_mul _).symm,q,v⟩
  | inl v =>
    obtain ⟨j,e⟩ := v
    have l : 0 < j := by
      apply Nat.lt_of_not_ge
      intro z
      rw [e,Nat.eq_zero_of_le_zero z,Nat.mul_zero] at q
      exact Nat.lt_irrefl _ q
    have lt : j < t := by
      rw [e]
      have u := Nat.mul_lt_mul_of_pos_right hp.1 l
      rw [Nat.one_mul] at u
      exact u
    obtain ⟨k,m,r,s,b⟩ := ih j lt l
    refine ⟨k+1,m,?_,s,b⟩
    rw [e,r,Nat.pow_succ,Nat.mul_comm (p^k) p,regroup]

theorem powerUnit (u : UnitAt a b) (k : Nat) : UnitAt (a^k) b := by
  induction k with
  | zero => exact ⟨1,refl _ _⟩
  | succ k ih =>
    rw [Nat.pow_succ]
    exact unitProduct ih u

theorem decompose (n : Nat) (q : 1 < n) :
    ∃ p k m, Prime p ∧ n = p^(k+1)*m ∧ 0 < m ∧ m < n ∧ UnitAt (p^(k+1)) m := by
  obtain ⟨p,h,d⟩ := find _ q
  obtain ⟨k,m,e,s,b⟩ := strip h n (Nat.lt_trans (Nat.zero_lt_succ _) q)
  cases k with
  | zero =>
    rw [Nat.pow_zero,Nat.one_mul] at e
    exact False.elim (b (e ▸ d))
  | succ k =>
    have v : Coprime p m := fun i f g => coprime h b i g f
    refine ⟨p,k,m,h,e,s,?_,powerUnit (inverse s v) _⟩
    rw [e]
    have l := Nat.lt_of_lt_of_le h.1 (Nat.le_mul_of_pos_left p (Nat.pow_pos (pos h) (n:=k)))
    have t := Nat.mul_lt_mul_of_pos_right l s
    rw [Nat.one_mul] at t
    exact t

theorem glue (u : UnitAt a b) {x y : Nat} (l : Same a x y) (r : Same b x y) :
    Same (a*b) x y := by
  obtain ⟨i,j,h⟩ := l
  have exchange : Same b (a*i) (a*j) := by
    apply left (c:=x)
    exact chain (fromEq _ h) (add (flip r) (refl _ _))
  obtain ⟨m,n,q⟩ := remove u exchange
  refine ⟨n,m,cancel (a*i) _ _ ?_⟩
  have z : a*i+a*b*m = a*j+a*b*n := by
    rw [regroup a b,regroup a b,← Nat.mul_add,← Nat.mul_add,q]
  rw [← Nat.add_assoc,← Nat.add_assoc,Nat.add_comm (a*i) x,Nat.add_comm (a*i) y,h,
    Nat.add_assoc,Nat.add_assoc,z]

end NyeStack.PrimeParts
