/-!
An injection into a finite initial interval cannot exceed its length.
Removing the last value by a swap makes the proof independent of an
ordering on the images. Surjectivity at equality needs no choice.
-/
namespace NyeStack.Hole
set_option genInjectivity false

def Separates (r : Nat) (f : Nat → Nat) :=
  ∀ i j, i < r → j < r → f i = f j → i = j

theorem bound (n r : Nat) (f : Nat → Nat) (lt : ∀ i, i < r → f i < n)
    (inj : Separates r f) : r ≤ n := by
  induction n generalizing r f with
  | zero =>
    cases r with
    | zero => exact Nat.le_refl _
    | succ r => exact False.elim (Nat.not_lt_zero _ (lt 0 (Nat.zero_lt_succ r)))
  | succ n ih =>
    cases r with
    | zero => exact Nat.zero_le _
    | succ r =>
      let g := fun i => if f i = n then f r else f i
      have big := Nat.lt_succ_self r
      have up := fun i (h : i < r) => Nat.lt_trans h big
      apply Nat.succ_le_succ
      apply ih r g
      · intro i h
        unfold g
        split
        · next e =>
          exact Nat.lt_of_le_of_ne (Nat.le_of_lt_succ (lt r big))
            (fun q => Nat.ne_of_lt h (inj i r (up i h) big (e.trans q.symm)))
        · next e => exact Nat.lt_of_le_of_ne (Nat.le_of_lt_succ (lt i (up i h))) e
      · intro i j h k
        unfold g
        split
        · next e =>
          split
          · next q => exact fun _ => inj i j (up i h) (up j k) (e.trans q.symm)
          · exact fun w => False.elim (Nat.ne_of_lt k (inj j r (up j k) big w.symm))
        · split
          · exact fun w => False.elim (Nat.ne_of_lt h (inj i r (up i h) big w))
          · exact inj i j (up i h) (up j k)

theorem witness (n : Nat) (P : Nat → Prop) (dec : ∀ i, P i ∨ ¬ P i) :
    (∃ i, i < n ∧ P i) ∨ ∀ i, i < n → ¬ P i := by
  induction n with
  | zero => exact .inr (fun i h => False.elim (Nat.not_lt_zero i h))
  | succ n ih =>
    rcases dec n with q|q
    · exact .inl ⟨n,Nat.lt_succ_self _,q⟩
    rcases ih with ⟨i,t,v⟩|no
    · exact .inl ⟨i,Nat.lt_succ_of_lt t,v⟩
    right
    intro i h
    rcases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ h) with rfl|l
    · exact q
    · exact no i l

theorem onto (n : Nat) (f : Nat → Nat) (lt : ∀ i, i < n → f i < n)
    (inj : Separates n f) (x : Nat) (l : x < n) : ∃ i, i < n ∧ f i = x := by
  rcases witness n (fun i => f i = x) (fun i => by exact Decidable.em _) with h|no
  · exact h
  let g := fun i => if i < n then f i else x
  apply False.elim
  apply Nat.not_succ_le_self n
  apply bound n (n+1) g
  · intro i _
    unfold g
    split
    · next e => exact lt i e
    · exact l
  · intro i j h k
    unfold g
    split
    · next a =>
      split
      · next b => exact inj i j a b
      · exact fun e => False.elim (no i a e)
    · next a =>
      split
      · next b => exact fun e => False.elim (no j b e.symm)
      · next b =>
        exact fun _ => Nat.le_antisymm (Nat.le_trans (Nat.le_of_lt_succ h) (Nat.le_of_not_lt b))
          (Nat.le_trans (Nat.le_of_lt_succ k) (Nat.le_of_not_lt a))

end NyeStack.Hole
