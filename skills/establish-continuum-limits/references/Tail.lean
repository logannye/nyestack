import Std

namespace Tail

def radius (A r : Rat) (n : Nat) : Rat := A / (1 - r) * r ^ n

theorem balance (A r : Rat) (hr : r < 1) (n : Nat) :
    radius A r n - radius A r (n + 1) = A * r ^ n := by
  have h := Rat.div_mul_cancel (a := A) (b := 1 - r) (by grind)
  have hx := congrArg (fun x : Rat => x * r ^ n) h
  unfold radius
  rw [Rat.pow_succ]
  grind

theorem telescoping (A r : Rat) (hr : r < 1) (d : Nat → Nat → Rat)
    (diag : ∀ i, d i i = 0)
    (triangle : ∀ i j k, d i k ≤ d i j + d j k)
    (step : ∀ i, d i (i+1) ≤ A * r ^ i) (n k : Nat) :
    d n (n+k) ≤ radius A r n - radius A r (n+k) := by
  induction k with
  | zero => rw [Nat.add_zero, diag]; grind
  | succ k ih =>
    rw [← Nat.add_assoc]
    have h := balance A r hr (n+k)
    have ht := triangle n (n+k) (n+k+1)
    have hs := step (n+k)
    grind

private theorem natAbove (x : Rat) : ∃ n : Nat, x < (n : Rat) := by
  refine ⟨x.ceil.toNat + 1, ?_⟩
  have hi : x.ceil ≤ (x.ceil.toNat : Int) := by omega
  have hc := Rat.intCast_le_intCast.mpr hi
  have hl := Rat.le_ceil (x := x)
  rw [Rat.intCast_natCast] at hc
  rw [Rat.natCast_add]
  grind

private theorem radius_nonneg (A r : Rat) (ha : 0 ≤ A) (h0 : 0 ≤ r) (h1 : r < 1) (n : Nat) :
    0 ≤ radius A r n := by
  have hp : 0 < 1 - r := by grind
  have hbase : 0 ≤ A / (1-r) := by
    have hd := Rat.div_mul_cancel (a := A) (b := 1-r) (by grind)
    apply Classical.byContradiction
    intro h
    have hn := Rat.mul_lt_mul_of_pos_right (show A / (1-r) < 0 by grind) hp
    grind
  exact Rat.mul_nonneg hbase (Rat.pow_nonneg h0)

theorem small_radius (A r : Rat) (ha : 0 ≤ A) (h0 : 0 ≤ r) (h1 : r < 1)
    (eps : Rat) (positive : 0 < eps) :
    ∃ N, ∀ n, N ≤ n → radius A r n < eps := by
  have hp : 0 < 1 - r := by grind
  have fall (n : Nat) : radius A r (n+1) = radius A r n * r := by
    unfold radius
    rw [Rat.pow_succ, Rat.mul_assoc]
  have once : ∃ k, radius A r k < eps := by
    apply Classical.byContradiction
    intro h
    have bound (n : Nat) : radius A r n + (n : Rat) * (eps * (1-r)) ≤ radius A r 0 := by
      induction n with
      | zero => grind
      | succ n ih =>
        have hn : eps ≤ radius A r n := by grind
        have hm := Rat.mul_le_mul_of_nonneg_right hn (Rat.le_of_lt hp)
        rw [fall, Rat.natCast_add]
        grind
    obtain ⟨N, hN⟩ := natAbove (radius A r 0 / (eps * (1-r)))
    have hs := (Rat.div_lt_iff (Rat.mul_pos positive hp)).mp hN
    have hb := bound N
    have hn := radius_nonneg A r ha h0 h1 N
    grind
  obtain ⟨N, hN⟩ := once
  refine ⟨N, fun n h => ?_⟩
  obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le h
  induction k with
  | zero => exact hN
  | succ k ih =>
    have hd := balance A r h1 (N+k)
    have hs : 0 ≤ A * r ^ (N+k) := Rat.mul_nonneg ha (Rat.pow_nonneg h0)
    rw [← Nat.add_assoc]
    grind

theorem forward (A r : Rat) (ha : 0 ≤ A) (h0 : 0 ≤ r) (h1 : r < 1)
    (d : Nat → Nat → Rat) (diag : ∀ i, d i i = 0)
    (triangle : ∀ i j k, d i k ≤ d i j + d j k)
    (step : ∀ i, d i (i+1) ≤ A * r ^ i)
    (eps : Rat) (positive : 0 < eps) :
    ∃ N, ∀ n, N ≤ n → ∀ k, d n (n+k) < eps := by
  obtain ⟨N, hs⟩ := small_radius A r ha h0 h1 eps positive
  refine ⟨N, fun n hn k => ?_⟩
  have ht := telescoping A r h1 d diag triangle step n k
  have h := hs n hn
  have hk := radius_nonneg A r ha h0 h1 (n+k)
  grind

theorem cauchy (A r : Rat) (ha : 0 ≤ A) (h0 : 0 ≤ r) (h1 : r < 1)
    (d : Nat → Nat → Rat) (diag : ∀ i, d i i = 0) (symm : ∀ i j, d i j = d j i)
    (triangle : ∀ i j k, d i k ≤ d i j + d j k)
    (step : ∀ i, d i (i+1) ≤ A * r ^ i)
    (eps : Rat) (positive : 0 < eps) :
    ∃ N, ∀ n m, N ≤ n → N ≤ m → d n m < eps := by
  obtain ⟨N, hs⟩ := forward A r ha h0 h1 d diag triangle step eps positive
  refine ⟨N, fun n m hn hm => ?_⟩
  rcases Nat.le_total n m with h | h
  · obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le h
    exact hs n hn k
  · obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le h
    rw [symm]
    exact hs m hm k

end Tail
#print axioms Tail.balance
#print axioms Tail.telescoping
#print axioms Tail.small_radius
#print axioms Tail.cauchy
