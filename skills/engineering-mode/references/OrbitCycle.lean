/-!
A checked path and its closing edge give periodic behavior forever.
Distinctness before the repeat also rules out every shorter positive
period, even if one ignores an arbitrary initial part of the orbit.
-/
namespace NyeStack.OrbitCycle
set_option genInjectivity false
variable {X : Type}

def run (f : X → X) (x : X) : Nat → X
  | 0 => x
  | n+1 => f (run f x n)

structure Path (f : X → X) (k p : Nat) where
  showAt : Nat → X
  positive : 0 < p
  edge : ∀ i, i < k+p → showAt (i+1) = f (showAt i)
  closes : showAt (k+p) = showAt k
  distinct : ∀ i j, i < k+p → j < k+p → showAt i = showAt j → i = j

def From (r : Nat → X) (start d : Nat) := ∀ n, start ≤ n → r (n+d) = r n
variable {f : X → X} {k p : Nat}

theorem through (c : Path f k p) (i : Nat) (h : i ≤ k+p) :
    run f (c.showAt 0) i = c.showAt i := by
  induction i with
  | zero => rfl
  | succ i ih => exact (congrArg f (ih (Nat.le_of_lt h))).trans (c.edge i h).symm

theorem forever (c : Path f k p) : From (run f (c.showAt 0)) k p := by
  intro n h
  induction h with
  | refl =>
    exact (through c _ (Nat.le_refl _)).trans
      (c.closes.trans (through c _ (Nat.le_add_right _ _)).symm)
  | step _ ih => rw [Nat.succ_add]; exact congrArg f ih

theorem skip (c : Path f k p) (t m : Nat) :
    run f (c.showAt 0) (k+t+m*p) = run f (c.showAt 0) (k+t) := by
  induction m with
  | zero => rw [Nat.zero_mul]; rfl
  | succ m ih =>
    have shift : (m+1)*p = m*p + p := by rw [Nat.mul_comm,Nat.mul_succ,Nat.mul_comm p m]
    rw [shift,← Nat.add_assoc]
    exact (forever c _ (Nat.le_trans (Nat.le_add_right _ t) (Nat.le_add_right _ _))).trans ih

theorem exactPeriod (c : Path f k p) :
    From (run f (c.showAt 0)) k p ∧
    ∀ m d, 0 < d → From (run f (c.showAt 0)) m d → p ≤ d := by
  refine ⟨forever c,?_⟩
  intro m d pos other
  apply Nat.le_of_not_lt
  intro small
  have t := other (k+m*p)
    (Nat.le_trans (Nat.le_mul_of_pos_right m c.positive) (Nat.le_add_left _ _))
  rw [Nat.add_assoc,Nat.add_comm (m*p),← Nat.add_assoc,skip c d m] at t
  have base : run f (c.showAt 0) (k+m*p) = run f (c.showAt 0) k := skip c 0 m
  rw [base] at t
  have lt := Nat.add_lt_add_left small k
  have h : k < k+p := Nat.add_lt_add_left c.positive k
  have same := (through c _ (Nat.le_of_lt lt)).symm.trans
    (t.trans (through c _ (Nat.le_of_lt h)))
  exact Nat.ne_of_lt (Nat.add_lt_add_left pos k) (c.distinct _ _ lt h same).symm

def twice (n x : Nat) := 2*x % n
def decode : Nat → Nat
  | 1 => 0
  | 2 => 1
  | 4 => 2
  | _ => 3

def fromOne (i : Nat) := 2^i % 12

theorem four (P : Nat → Prop) (a : P 0) (b : P 1) (c : P 2) (d : P 3)
    (i : Nat) (h : i < 4) : P i := by
  cases i with
  | zero => exact a
  | succ i =>
    cases i with
    | zero => exact b
    | succ i =>
      cases i with
      | zero => exact c
      | succ i =>
        cases i with
        | zero => exact d
        | succ i =>
          exact False.elim (Nat.not_lt_of_le (Nat.succ_le_succ (Nat.succ_le_succ
            (Nat.succ_le_succ (Nat.succ_le_succ (Nat.zero_le i))))) h)

def twelve : Path (twice 12) 2 2 where
  showAt := fromOne
  positive := by decide
  edge := four (fun i => fromOne (i+1) = twice 12 (fromOne i)) rfl rfl rfl rfl
  closes := rfl
  distinct := by
    intro i j a b h
    have t := four (fun n => decode (fromOne n) = n) rfl rfl rfl rfl
    exact (t i a).symm.trans ((congrArg decode h).trans (t j b))

theorem witness :
    From (run (twice 12) 1) 2 2 ∧
    ∀ m d, 0 < d → From (run (twice 12) 1) m d → 2 ≤ d := exactPeriod twelve

def label (x : Nat) := if x < 8 then 0 else 1

theorem hidden : label 2 = label 4 ∧ label (twice 12 2) ≠ label (twice 12 4) :=
  ⟨rfl,by decide⟩

end NyeStack.OrbitCycle
