import LinearMass
import Transit
/-!
The pair (a,b) transforms one beam component to (a I + b S)/(a+b).
S is the same source in each segment, zero on polarized components
of an unpolarized source. The equations are cleared of denominators.
To divide, the receiver must check the scales in its field.
-/
namespace NyeStack.Slab
set_option genInjectivity false
open LinearMass
variable {X : Type} (s : Scalar X)

structure Layer (X : Type) where
  transmission : X
  emission : X

def scale (x : Layer X) := s.add x.transmission x.emission
def pass (x : Layer X) (i src : X) :=
  s.add (s.mul x.transmission i) (s.mul x.emission src)

def join (x y : Layer X) : Layer X :=
  ⟨s.mul y.transmission x.transmission,
   s.add (s.mul y.transmission x.emission) (s.mul y.emission (scale s x))⟩

theorem factor (a b x : X) :
    s.mul (s.add a b) x = s.add (s.mul a x) (s.mul b x) := by
  rw [s.times,s.expand,s.times x a,s.times x b]

theorem scales (x y : Layer X) :
    scale s (join s x y) = s.mul (scale s y) (scale s x) := by
  unfold join scale
  rw [factor s,s.expand y.transmission,s.assoc]

theorem splitBeam (x y : Layer X) (i src : X) :
    pass s (join s x y) i src =
      pass s y (pass s x i src) (s.mul (scale s x) src) := by
  unfold pass join
  rw [factor s,s.group,s.group,s.group,s.expand,s.assoc]

theorem fixed (x : Layer X) (src : X) :
    pass s x src src = s.mul (scale s x) src :=
  (factor s _ _ _).symm

theorem transparent (t i src : X) :
    pass s ⟨t,s.zero⟩ i src = s.mul (scale s ⟨t,s.zero⟩) i := by
  unfold pass scale
  rw [s.times s.zero src,s.absorb,s.commute _ s.zero,s.empty,
      s.commute _ s.zero,s.empty]

def half (n : Nat) : Layer Nat := ⟨1,Transit.rest (2^n) 1⟩

theorem size (n : Nat) : scale counts (half n) = 2^n := by
  change 1 + Transit.rest (2^n) 1 = _
  rw [Nat.add_comm,Transit.remainder _ _ (Nat.pow_pos (by decide))]

theorem product (m n : Nat) : 2^(m+n) = (2:Nat)^n * 2^m := by
  induction n with
  | zero => exact (Nat.one_mul _).symm
  | succ n ih =>
    change (2:Nat)^((m+n)+1) = (2:Nat)^(n+1)*2^m
    rw [Nat.pow_succ,Nat.pow_succ,ih,Weighted.regroup,Weighted.regroup,Nat.mul_comm (2^m) 2]

theorem combined (m n : Nat) : join counts (half m) (half n) = half (m+n) := by
  have h := scales counts (half m) (half n)
  rw [size,size] at h
  have k := size (m+n)
  rw [product] at k
  have e : 1 + (join counts (half m) (half n)).emission = 1 + (half (m+n)).emission :=
    h.trans k.symm
  rw [Nat.add_comm 1,Nat.add_comm 1] at e
  exact congrArg (Layer.mk 1) (Transit.cancel _ _ _ e)

theorem layers (m n i src : Nat) :
    pass counts (half (m+n)) i src =
      pass counts (half n) (pass counts (half m) i src) ((2^m)*src) := by
  rw [← combined,splitBeam,size]
  rfl

theorem vacuum :
    pass counts (half 0) 10 0 = 10 ∧
    pass counts (half 1) 10 0 = 10 ∧
    pass counts (half 1) 10 0 ≠ scale counts (half 1)*10 ∧
    pass counts (half 2) 10 2 = 16 :=
  ⟨rfl,rfl,by decide,rfl⟩

end NyeStack.Slab
