namespace Currents

structure Edge where
  src : Nat
  dst : Nat
  weight : Nat

def mass (keep : Nat → Nat → Bool) : List Edge → Nat
  | [] => 0
  | e :: es => (if keep e.src e.dst then e.weight else 0) + mass keep es

def outgoing (label : Nat → Bool) := mass (fun i _ => label i)
def incoming (label : Nat → Bool) := mass (fun _ j => label j)
def across (label : Nat → Bool) := mass (fun i j => label i && !label j)
def back (label : Nat → Bool) := mass (fun i j => !label i && label j)

theorem cut (label : Nat → Bool) (es : List Edge) :
    outgoing label es + back label es = incoming label es + across label es := by
  unfold outgoing incoming back across
  induction es with
  | nil => rfl
  | cons e es ih =>
    simp only [mass]
    apply (Nat.add_add_add_comm _ _ _ _).trans
    apply Eq.trans _ (Nat.add_add_add_comm _ _ _ _).symm
    rw [ih]
    apply congrArg (fun x => x + _)
    rcases Bool.eq_false_or_eq_true (label e.src) with h | h <;>
      rcases Bool.eq_false_or_eq_true (label e.dst) with k | k <;> simp [h, k]

theorem binaryBalance (label : Nat → Bool) (es : List Edge)
    (stationary : outgoing label es = incoming label es) :
    across label es = back label es := by
  have h := cut label es
  rw [stationary] at h
  exact (Nat.add_left_cancel h).symm

end Currents

#print axioms Currents.cut
#print axioms Currents.binaryBalance
