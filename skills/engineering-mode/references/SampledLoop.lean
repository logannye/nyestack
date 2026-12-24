import PlantProbe
import Transit
import Weighted

/-!
State and command use signed pairs of integer ticks on one common scale.
The plant coefficients have denominator d. A legal trajectory solves
the original exact equations. There is no rounding step.
-/
namespace NyeStack.SampledLoop
open PlantProbe
set_option genInjectivity false

def Magnitude (x : Pair) (r : Nat) := x.1 = x.2 + r ∨ x.2 = x.1 + r
def Closed (p : Plant) (d : Nat) (x z y : Pair) := fits p x (z.2,z.1) y d

theorem magnitude (x : Pair) : ∃ r, Magnitude x r := by
  cases Nat.le_total x.1 x.2 with
  | inl h =>
    obtain ⟨k,e⟩ := Nat.le.dest h
    exact ⟨k,.inr e.symm⟩
  | inr h =>
    obtain ⟨k,e⟩ := Nat.le.dest h
    exact ⟨k,.inl e.symm⟩

theorem cancel (u v w : Nat) (h : u+v=u+w) : v=w :=
  Transit.cancel _ _ _ ((Nat.add_comm v u).trans (h.trans (Nat.add_comm u w)))

theorem opposite (a b x y : Nat) (e : a=b+x) (f : b=a+y) : x=y := by
  rw [f,Nat.add_assoc] at e
  have h : y+x = 0 := cancel a _ _ e.symm
  cases x with
  | succ x => cases h
  | zero => exact h.symm

theorem size (x : Pair) (r s : Nat) (e : Magnitude x r) (f : Magnitude x s) : r=s := by
  cases e with
  | inl h =>
    cases f with
    | inl k => exact cancel _ _ _ (h.symm.trans k)
    | inr k => exact opposite _ _ _ _ h k
  | inr h =>
    cases f with
    | inr k => exact cancel _ _ _ (h.symm.trans k)
    | inl k => exact opposite _ _ _ _ h k

theorem offset (a b c d r : Nat) (h : a=b+r) (e : a+d=b+c) : c=d+r := by
  rw [h,Nat.add_assoc,Nat.add_comm r] at e
  exact (cancel _ _ _ e).symm

theorem scale (x : Pair) (r n : Nat) (h : Magnitude x r) :
    Magnitude (n*x.1,n*x.2) (n*r) := by
  cases h with
  | inl e => exact .inl ((congrArg (n*·) e).trans (Nat.mul_add _ _ _))
  | inr e => exact .inr ((congrArg (n*·) e).trans (Nat.mul_add _ _ _))

theorem close (p : Plant) (d g : Nat) (gain : feedback p g) (x y : Pair) :
    Closed p d x x y ↔ g*x.1 + d*y.2 = g*x.2 + d*y.1 := by
  change (p.a*x.1 + p.b*x.2 + d*y.2 = p.a*x.2 + p.b*x.1 + d*y.1) ↔ _
  rw [response p g _ gain,response p g _ gain,Nat.add_assoc (p.b*x.1),
    Nat.add_assoc (p.b*x.2),Nat.add_comm (g*x.1),Nat.add_comm (g*x.2),
    ← Nat.add_assoc (p.b*x.1),← Nat.add_assoc (p.b*x.2),Nat.add_comm (p.b*x.2) (p.b*x.1),
    Nat.add_assoc,Nat.add_assoc (p.b*x.1+p.b*x.2)]
  exact ⟨cancel _ _ _,congrArg (_+·)⟩

theorem oneStep (p : Plant) (d g : Nat) (gain : feedback p g) (x y : Pair)
    (ok : Closed p d x x y) (r s : Nat) (a : Magnitude x r) (b : Magnitude y s) :
    d*s = g*r := by
  have h := (close _ _ _ gain x y).mp ok
  refine size (d*y.1,d*y.2) _ _ (scale y s d b) ?_
  cases scale x r g a with
  | inl e => exact .inl (offset _ _ _ _ _ e h)
  | inr e => exact .inr (offset _ _ _ _ _ e h.symm)

inductive Run (p : Plant) (d : Nat) : Nat → Pair → Pair → Prop where
  | nil (x) : Run p d 0 x x
  | cons {k x y z} : Closed p d x x y → Run p d k y z → Run p d (k+1) x z

theorem iterated (p : Plant) (d g : Nat) (gain : feedback p g)
    {n : Nat} {x z : Pair} (steps : Run p d n x z)
    (r s : Nat) (a : Magnitude x r) (b : Magnitude z s) :
    d^n * s = g^n * r := by
  induction steps generalizing r with
  | nil x =>
    rw [size x r s a b]
    rfl
  | @cons k x y z edge _ ih =>
    obtain ⟨t,m⟩ := magnitude y
    have e := oneStep p d g gain _ _ edge r t a m
    rw [Nat.pow_succ,Nat.pow_succ,Nat.mul_comm (d^k),Weighted.regroup,
      ih _ m b,← Weighted.regroup,Nat.mul_comm d,Weighted.regroup,e,Weighted.regroup]

theorem half {n : Nat} {x y : Pair} (steps : Run ⟨3,2⟩ 2 n x y)
    (r s : Nat) (a : Magnitude x r) (b : Magnitude y s) :
    2^n * s = 1^n * r :=
  iterated ⟨3,2⟩ 2 1 rfl steps _ _ a b

theorem late :
    Closed ⟨3,2⟩ 2 (2,0) (0,2) (5,0) ∧ ¬Closed ⟨3,2⟩ 2 (2,0) (2,0) (5,0) :=
  ⟨rfl,fun h => (show 6 ≠ 14 by decide) h⟩

end NyeStack.SampledLoop
