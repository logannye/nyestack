import Std

namespace Flow

def floorBound (q defect : Rat) : Rat := defect / (1 - q)

theorem fixed_envelope (q defect : Rat) (hq : q < 1) :
    q * floorBound q defect + defect = floorBound q defect := by
  have h := Rat.div_mul_cancel (a := defect) (b := 1 - q) (by grind)
  unfold floorBound
  grind

theorem transport (q defect : Rat) (e : Nat → Rat)
    (nonneg : 0 ≤ q) (small : q < 1)
    (step : ∀ i, e (i + 1) ≤ q * e i + defect) (n : Nat) :
    e n ≤ floorBound q defect + (e 0 - floorBound q defect) * q ^ n := by
  induction n with
  | zero => rw [Rat.pow_zero]; grind
  | succ n ih =>
    have hb := Rat.mul_le_mul_of_nonneg_left ih nonneg
    have hn := step n
    have hf := fixed_envelope q defect small
    rw [Rat.pow_succ]
    grind

def orbit : Nat → Rat
  | 0 => 0
  | n + 1 => (1 + orbit n * orbit n) * (1 / 4)

theorem in_box (n : Nat) : 0 ≤ orbit n ∧ orbit n ≤ 1/2 := by
  induction n with
  | zero => simp [orbit]; grind
  | succ n ih =>
    have h := Rat.mul_nonneg ih.1 ih.1
    have k := Rat.mul_le_mul_of_nonneg_left ih.2 ih.1
    rw [orbit]
    grind

theorem increments (n : Nat) :
    0 ≤ orbit (n+1) - orbit n ∧ orbit (n+1) - orbit n ≤ 1/4 * (1/4)^n := by
  induction n with
  | zero => simp [orbit]; grind
  | succ n ih =>
    have a := in_box n
    have b := in_box (n+1)
    have low := Rat.mul_nonneg ih.1 (show 0 ≤ orbit (n+1) + orbit n by grind)
    have high := Rat.mul_le_mul_of_nonneg_left (show orbit (n+1) + orbit n ≤ 1 by grind) ih.1
    have h : orbit (n+1) = (1 + orbit n * orbit n) * (1 / 4) := rfl
    have h' : orbit (n+1+1) = (1 + orbit (n+1) * orbit (n+1)) * (1 / 4) := rfl
    rw [h', Rat.pow_succ]
    grind

end Flow
#print axioms Flow.in_box
#print axioms Flow.increments
#print axioms Flow.fixed_envelope
#print axioms Flow.transport
