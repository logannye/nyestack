import LinearMass

/-! Joint errors as loadings on common orthogonal, unit-variance coordinates.
Every row is on one scale. The contrast uses the differences of loadings. -/
namespace NyeStack.SharedError
set_option genInjectivity false

structure Factor where
  a : Nat
  b : Nat
  d : Nat
  gap : a + d = b ∨ b + d = a

def first (f : Factor) := f.a * f.a
def second (f : Factor) := f.b * f.b
def common (f : Factor) := f.a * f.b
def difference (f : Factor) := f.d * f.d

theorem expand (a d : Nat) :
    a*a + (a+d)*(a+d) = d*d + (a*(a+d) + a*(a+d)) := by
  have dist : (a+d)*(a+d) = a*(a+d) + d*(a+d) := by
    rw [Nat.mul_add (a+d),Nat.mul_comm (a+d) a,Nat.mul_comm (a+d) d]
  rw [dist,Nat.mul_add d,Nat.mul_comm d a,Nat.add_left_comm (a*(a+d)),
    ← Nat.add_assoc (a*a),← Nat.mul_add,← Nat.add_assoc,Nat.add_comm _ (d*d)]

theorem squared (f : Factor) :
    first f + second f = difference f + (common f + common f) := by
  unfold first second difference common
  cases f.gap with
  | inl h =>
    rw [← h]
    exact expand _ _
  | inr h =>
    rw [← h,Nat.add_comm _ (f.b*f.b),Nat.mul_comm (f.b+f.d) f.b]
    exact expand _ _

def sum (f : Factor → Nat) : List Factor → Nat
  | [] => 0
  | x::xs => f x + sum f xs

theorem cross (a b c d : Nat) : a + b + (c+d) = a + c + (b+d) :=
  LinearMass.cross LinearMass.counts a b c d

theorem variance (fs : List Factor) :
    sum first fs + sum second fs =
      sum difference fs + (sum common fs + sum common fs) := by
  induction fs with
  | nil => rfl
  | cons f fs ih =>
    rw [sum,sum,cross,squared,ih,cross (difference f),cross (common f)]
    rfl

inductive Score where
  | exactMatch
  | conflict
  | finite (numerator denominator : Nat)

def score (scale : Nat) : Nat → Nat → Score
  | 0,0 => .exactMatch
  | _+1,0 => .conflict
  | gap,v+1 => .finite (scale * (gap*gap)) (v+1)

theorem exclusive (s g v : Nat) : score s g v = .conflict ↔ v = 0 ∧ 0 < g := by
  cases v with
  | zero =>
    cases g with
    | zero => exact ⟨(fun h => nomatch h),fun h => False.elim (Nat.not_succ_le_self 0 h.2)⟩
    | succ n => exact ⟨fun _ => ⟨rfl,Nat.succ_pos _⟩,fun _ => rfl⟩
  | succ n => cases g <;> exact ⟨(fun h => nomatch h),fun h => nomatch h.1⟩

def calibration : Factor := ⟨3,3,0,.inl rfl⟩
def pair : List Factor := [calibration,⟨1,0,1,.inr rfl⟩,⟨0,1,1,.inl rfl⟩]

theorem compare :
    sum first pair + sum second pair = sum difference pair + 18 ∧
    sum difference pair = 2 ∧ score 10 1 (sum difference pair) = .finite 10 2 :=
  ⟨variance pair,rfl,rfl⟩

theorem wrongNoise : sum first pair + sum second pair ≠ sum difference pair :=
  show 20 ≠ 2 by decide

theorem singular : score 10 1 (sum difference [calibration]) = .conflict :=
  (exclusive _ _ _).mpr ⟨rfl,Nat.le_refl _⟩

end NyeStack.SharedError
