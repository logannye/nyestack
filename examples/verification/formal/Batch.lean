import Reserve

/- All or nothing. A failed batch leaves the original balance intact. Requests
   are consumed once, in order, including repeats and zeroes. -/
namespace Batch

def run (free : Nat) : List Nat → Option Nat
  | [] => some free
  | q :: qs => (reserve free q).bind fun left => run left qs

theorem exact (qs : List Nat) (free result : Nat) :
    run free qs = some result ↔ qs.sum ≤ free ∧ result + qs.sum = free := by
  induction qs generalizing free with
  | nil => simp [run, eq_comm]
  | cons q qs ih =>
    cases h : reserve free q with
    | none =>
      have tooMuch : ¬ q ≤ free := by
        intro ok
        have yes := (reserve_exact free q (free - q)).mpr ⟨ok, Nat.sub_add_cancel ok⟩
        rw [h] at yes
        contradiction
      simp [run, h]
      omega
    | some left =>
      have step := (reserve_exact free q left).mp h
      simp [run, h, ih]
      omega

def commit (free : Nat) (qs : List Nat) : Nat := (run free qs).getD free

theorem unchanged (free : Nat) (qs : List Nat) (over : free < qs.sum) :
    commit free qs = free := by
  cases h : run free qs with
  | none => simp [commit, h]
  | some n => exact False.elim (Nat.not_le_of_lt over ((exact qs free n).mp h).1)

theorem bounded (qs : List Nat) (free left : Nat) (fits : free < 2^64)
    (ok : run free qs = some left) : left < 2^64 ∧ qs.sum < 2^64 := by
  have result := (exact qs free left).mp ok
  omega

example : run 6 [3, 0, 3] = some 0 := by decide
example : commit 6 [3, 0, 4] = 6 := by decide
example : run 3 [2, 2] = none := by decide

#print axioms exact
#print axioms unchanged
#print axioms bounded

end Batch
