import LinearMass

/-!
Zero-based rows carry a positive entry at the diagonal and the
opposite entry one column later. Use common scaled weights for a
finite window. Keep both signs so no subtraction can silently truncate.
-/
namespace NyeStack.OuterCorner
set_option genInjectivity false
open LinearMass

def spike (i w j : Nat) := if j = i then w else 0
def pos (w : Vec Nat) (i : Nat) := spike i (w i)
def neg (w : Vec Nat) (i : Nat) := spike (i+1) (w i)
def block (r c : Nat) (a : Matrix Nat) := total counts r (fun i => total counts c (a i))

theorem outside (n i w : Nat) (h : n ≤ i) : total counts n (spike i w) = 0 := by
  apply Eq.trans _ (zero counts n)
  apply agree
  intro j l
  unfold spike
  split
  · rename_i q; exact False.elim (Nat.ne_of_lt (Nat.lt_of_lt_of_le l h) q)
  · rfl

theorem inside (n i w : Nat) (h : i < n) : total counts n (spike i w) = w := by
  induction n with
  | zero => exact False.elim (Nat.not_lt_zero _ h)
  | succ n ih =>
    change total counts n (spike i w) + spike i w n = _
    unfold spike
    split
    · rename_i eq
      rw [eq]
      exact (congrArg (fun x => x+w) (outside i i w (Nat.le_refl _))).trans (Nat.zero_add _)
    · rename_i ne
      have l := Nat.lt_of_le_of_ne (Nat.le_of_lt_succ h) (fun e => ne e.symm)
      exact ih l

theorem completeRows (w : Vec Nat) (r c : Nat) (h : r < c) :
    block r c (pos w) = block r c (neg w) := by
  apply agree
  intro i l
  exact (inside c i _ (Nat.lt_trans l h)).trans
    (inside c (i+1) _ (Nat.lt_of_le_of_lt l h)).symm

theorem corner (w : Vec Nat) (n : Nat) :
    block (n+1) (n+1) (pos w) = block (n+1) (n+1) (neg w) + w n := by
  change block n (n+1) (pos w) + total counts (n+1) (spike n (w n)) =
    block n (n+1) (neg w) + total counts (n+1) (spike (n+1) (w n)) + w n
  rw [completeRows w _ _ (Nat.lt_succ_self _),inside _ _ _ (Nat.lt_succ_self _),
    outside _ _ _ (Nat.le_refl _),Nat.add_zero]

theorem shapes (w : Vec Nat) (n : Nat) :
    block (n+1) (n+1) (pos w) = block (n+1) (n+1) (neg w) + w n ∧
    block (n+1) (n+2) (pos w) = block (n+1) (n+2) (neg w) :=
  ⟨corner w n,completeRows _ _ _ (Nat.lt_succ_self _)⟩

theorem obstruction (n : Nat) :
    let w := fun _ : Nat => 1
    block (n+1) (n+1) (pos w) ≠ block (n+1) (n+1) (neg w) ∧
    block (n+1) (n+2) (pos w) = block (n+1) (n+2) (neg w) := by
  obtain ⟨a,b⟩ := shapes (fun _ => 1) n
  exact ⟨fun eq => Nat.ne_of_lt (Nat.lt_succ_self _) (eq.symm.trans a),b⟩

end NyeStack.OuterCorner
