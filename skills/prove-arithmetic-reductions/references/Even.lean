import Std

namespace ErdosStraus

-- Repeated denominators are allowed. All three witnesses are positive naturals.
theorem evenIdentity (k : Nat) (hk : 0 < k) :
    0 < 2 * k ∧
    (4 : Rat) / ↑(2 * k : Nat) =
      1 / (k : Rat) + 1 / ↑(2 * k : Nat) + 1 / ↑(2 * k : Nat) := by
  have pos : 0 < 2 * k := Nat.mul_pos (by decide) hk
  have h : (k : Rat) ≠ 0 := fun e => (Nat.ne_of_gt hk) (Rat.natCast_eq_zero_iff.mp e)
  have hd : ((2 * k : Nat) : Rat) ≠ 0 :=
    fun e => (Nat.ne_of_gt pos) (Rat.natCast_eq_zero_iff.mp e)
  refine ⟨pos, ?_⟩
  have twice : (1 : Rat) / (k : Rat) * ↑(2 * k : Nat) = 2 := by
    rw [Rat.natCast_mul, Rat.mul_comm (↑(2 : Nat) : Rat), ← Rat.mul_assoc,
        Rat.div_mul_cancel h, Rat.one_mul]
    rfl
  -- Multiply by the positive common denominator, then divide back.
  symm
  apply (Rat.mul_div_cancel hd).symm.trans
  rw [Rat.add_mul, Rat.add_mul, twice, Rat.div_mul_cancel hd,
      show (2 : Rat) + 1 + 1 = 4 by decide +kernel]

theorem positiveEven (n : Nat) (hn : 2 ≤ n) (heven : 2 ∣ n) :
    ∃ x y z : Nat, 0 < x ∧ 0 < y ∧ 0 < z ∧
      (4 : Rat) / n = 1 / (x : Rat) + 1 / (y : Rat) + 1 / (z : Rat) := by
  obtain ⟨k, rfl⟩ := heven
  have hk : 0 < k := by omega
  obtain ⟨pos, h⟩ := evenIdentity k hk
  exact ⟨k, 2 * k, 2 * k, hk, pos, pos, h⟩

end ErdosStraus
