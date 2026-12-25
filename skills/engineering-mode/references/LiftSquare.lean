import SquareCover
/-!
A linear correction lifts a square across a prime step. The size of
the correction is a parameter. For powers of two its size is half
the old modulus, so the doubled cross term still has a unit slope.
-/
namespace NyeStack.LiftSquare
set_option genInjectivity false
open Weighted Residue CommonFactor PrimeParts SquareCover
variable {p a m x d c : Nat}

theorem linearize (t : Nat) (crossing : d+d = m*c) (small : Divides (m*p) (d*d)) :
    Same (m*p) ((x+d*t)*(x+d*t)) (x*x + m*(c*x*t)) := by
  have v : Same (m*p) (d*t*(d*t)) 0 := by
    rw [times]
    have w := scale (t*t) (dvdZero small)
    rw [Nat.zero_mul] at w
    exact w
  have mid : x*(d*t) + d*t*x = m*(c*x*t) := by
    rw [Nat.mul_comm x,swap d t,← distribute,← distribute,crossing,regroup m,regroup m]
  rw [distribute,Nat.mul_add,Nat.mul_add,← Nat.add_assoc,Nat.add_assoc (x*x),mid]
  have z := add (refl (m*p) (x*x + m*(c*x*t))) v
  rw [Nat.add_zero] at z
  exact z

theorem adjust {u : Nat} (hp : Prime p) (pm : 0 < m) (unit : UnitAt u p)
    (h : Same m (x*x) a) :
    ∃ t, Same (m*p) (x*x + m*(u*t)) a := by
  obtain ⟨i,j,e⟩ := h
  cases p with
  | zero => exact False.elim (Nat.lt_irrefl _ (pos hp))
  | succ k =>
    obtain ⟨t,_,w⟩ := Lifts.solution (j*k+i) (pos hp) unit
    have z := add (refl (k+1) j) w
    rw [← Nat.add_assoc] at z
    have v := add (negative k j) (refl (k+1) i)
    rw [Nat.zero_add] at v
    have q := (Lifts.unscale pm).mpr (chain z v)
    refine ⟨t,left (c:=m*i) ?_⟩
    rw [← Nat.add_assoc,Nat.add_comm (m*i),e,Nat.add_assoc,← Nat.mul_add,Nat.add_comm (m*i)]
    exact add (refl _ _) q

theorem step (hp : Prime p) (pm : 0 < m) (crossing : d+d = m*c)
    (small : Divides (m*p) (d*d)) (slope : UnitAt (c*x) p)
    (h : Same m (x*x) a) : Root (m*p) a := by
  obtain ⟨t,q⟩ := adjust hp pm slope h
  exact ⟨x+d*t,chain (linearize t crossing small) q⟩

theorem rootUnit (hp : Prime p) (u : UnitAt a p) (v : Divides p m)
    (h : Same m (x*x) a) : UnitAt x p := by
  apply invert hp
  intro z
  apply apart u hp.1
  have w := scale x (dvdZero z)
  rw [Nat.zero_mul] at w
  exact zeroDvd (chain (flip (restrict v h)) w)

theorem dividesPower (p k : Nat) : Divides p (p^(k+1)) := by
  rw [Nat.pow_succ,Nat.mul_comm]
  exact ⟨_,rfl⟩

theorem oddLift (hp : Prime p) (g : 2 < p) (u : UnitAt a p) (r : Root p a)
    (k : Nat) : Root (p^(k+1)) a := by
  induction k with
  | zero =>
    rw [Nat.pow_succ,Nat.pow_zero,Nat.one_mul]
    exact r
  | succ k ih =>
    obtain ⟨x,h⟩ := ih
    have v := dividesPower p k
    have z := rootUnit hp u v h
    rw [Nat.pow_succ]
    exact step hp (Nat.pow_pos (pos hp))
      (by rw [Nat.mul_succ,Nat.mul_one] : p^(k+1)+p^(k+1) = p^(k+1)*2)
      (Lifts.together _ v) (unitProduct (smallUnit hp (by decide) g) z) h

theorem two : Prime 2 := by
  refine ⟨by decide,?_⟩
  intro t h l
  exact False.elim (Nat.not_lt_of_le h l)

theorem evenStep (w : Nat) (l : 0 < w) (r : Root (w*8) 17) : Root (w*8*2) 17 := by
  obtain ⟨x,h⟩ := r
  have v : Divides 2 (w*8) := ⟨4*w,by rw [← regroup,Nat.mul_comm w]⟩
  have u := rootUnit two (by exact ⟨1,0,8,rfl⟩ : UnitAt 17 2) v h
  have factor : Divides (w*8*2) (w*4*(w*4)) := by
    refine ⟨w,?_⟩
    rw [times,regroup,regroup w 8,swap w (8*2)]
    exact (regroup w w 16).symm
  have slope : UnitAt (1*x) 2 := by rw [Nat.one_mul]; exact u
  exact step two (Nat.mul_pos l (by decide))
    (by rw [Nat.mul_one,← Nat.mul_add] : w*4+w*4 = w*8*1) factor slope h

theorem evenLift (k : Nat) : Root (2^k) 17 := by
  have high : Root (2^k*8) 17 := by
    induction k with
    | zero => exact ⟨1,2,0,rfl⟩
    | succ k ih =>
      rw [Nat.pow_succ,swap]
      exact evenStep _ (Nat.pow_pos (by decide)) ih
  obtain ⟨x,h⟩ := high
  exact ⟨x,restrict ⟨8,rfl⟩ h⟩

end NyeStack.LiftSquare
