import Std

/- An observer has authenticated the measurement and decoded the binding, including
   subject, inputs, metric, source unit and window. A key denotes that full tuple.
   Decoding, authorization, integer limits and timekeeping are separate obligations. -/
namespace Handoff

structure Interval where
  key : Nat
  low : Nat
  high : Nat
  deriving DecidableEq

def accepts (provider need : Interval) (scale : Nat) : Bool :=
  decide (provider.key = need.key ∧ 0 < scale ∧ provider.low ≤ provider.high ∧
          need.low ≤ provider.low * scale ∧ provider.high * scale ≤ need.high)

theorem exact_decision (p n : Interval) (s : Nat) :
    accepts p n s = true ↔ p.key = n.key ∧ 0 < s ∧ p.low ≤ p.high ∧
      n.low ≤ p.low * s ∧ p.high * s ≤ n.high := by
  simp [accepts]

theorem within_limit (p n : Interval) (s : Nat) (actual : Nat → Nat)
    (sound : p.low ≤ actual p.key ∧ actual p.key ≤ p.high)
    (accepted : accepts p n s = true) :
    n.low ≤ actual n.key * s ∧ actual n.key * s ≤ n.high := by
  obtain ⟨same, _, _, lo, hi⟩ := (exact_decision p n s).mp accepted
  rw [← same]
  exact ⟨Nat.le_trans lo (Nat.mul_le_mul_right s sound.1), Nat.le_trans (Nat.mul_le_mul_right s sound.2) hi⟩

theorem transitive (p m n : Interval) (s t : Nat)
    (a : accepts p m s = true) (b : accepts m n t = true) :
    accepts p n (s * t) = true := by
  obtain ⟨pm, posS, valid, lo, hi⟩ := (exact_decision p m s).mp a
  obtain ⟨mn, posT, _, lo', hi'⟩ := (exact_decision m n t).mp b
  apply (exact_decision p n (s*t)).mpr
  refine ⟨pm.trans mn, Nat.mul_pos posS posT, valid, ?_, ?_⟩
  · rw [← Nat.mul_assoc]
    exact Nat.le_trans lo' (Nat.mul_le_mul_right t lo)
  · rw [← Nat.mul_assoc]
    exact Nat.le_trans (Nat.mul_le_mul_right t hi) hi'

def disconnected (p copy : Interval) (upper limit : Nat) : Bool :=
  decide (p.key = copy.key ∧ p.high ≤ upper ∧ copy.high ≤ limit)

theorem counterexample :
    disconnected ⟨7,0,40⟩ ⟨7,0,20⟩ 40 20 = true ∧
    accepts ⟨7,0,40⟩ ⟨7,0,20⟩ 1 = false := by decide
example : accepts ⟨7,0,20⟩ ⟨7,0,20⟩ 1 = true := by decide
example : accepts ⟨7,2,19⟩ ⟨7,1,20⟩ 1 = true := by decide
example : accepts ⟨8,2,19⟩ ⟨7,1,20⟩ 1 = false := by decide
example : accepts ⟨7,0,20⟩ ⟨7,0,20000⟩ 1000 = true := by decide

#print axioms exact_decision
#print axioms within_limit
#print axioms transitive
#print axioms counterexample
end Handoff
