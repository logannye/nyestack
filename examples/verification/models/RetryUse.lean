import Ever
/-!
The target gets two tickets. Retry gets one ticket. The fourth
ticket enters a closed class in which the target cannot be reached.
-/
namespace NyeStack.RetryUse
set_option genInjectivity false
open Weighted Deadline Ever

inductive State | wait | win | miss
open State
def kernel : Kernel State State where
  atRow
    | wait => ⟨[(wait,1),(win,2),(miss,1)],by decide⟩
    | win => ⟨[(win,4)],by decide⟩
    | miss => ⟨[(miss,4)],by decide⟩
  denominator := 4
  nonzero := by decide
  common x := by cases x <;> rfl

def payoff : State → Nat
  | wait => 0
  | win => 1
  | miss => 0

def numerator : State → Nat
  | wait => 2
  | win => 3
  | miss => 0

def unpaid : State → Nat
  | wait => 2
  | win => 0
  | miss => 0

theorem harmonic (x : State) :
    integral numerator (kernel.atRow x).rows = kernel.denominator * numerator x := by
  cases x <;> rfl

theorem splitAt (x : State) : numerator x = 3*payoff x + unpaid x := by
  cases x <;> rfl

theorem tail (n : Nat) (x : State) : value kernel unpaid n x = unpaid x := by
  have h (y : State) : integral unpaid (kernel.atRow y).rows = 1*unpaid y := by
    cases y <;> rfl
  have one (m : Nat) : (1:Nat)^m=1 := by
    induction m with
    | zero => rfl
    | succ m ih => rw [Nat.pow_succ,ih]
  rw [eigen kernel _ _ h,one,Nat.one_mul]

theorem grows (n : Nat) : n < kernel.denominator^n := by
  change n < (4:Nat)^n
  induction n with
  | zero => exact Nat.zero_lt_succ 0
  | succ n ih =>
    rw [Nat.pow_succ,Nat.mul_succ]
    exact Nat.lt_of_le_of_lt ih
      (Nat.lt_of_lt_of_le (Nat.lt_add_of_pos_left (Nat.mul_pos (Nat.pow_pos (by decide))
        (by decide : (0:Nat)<3))) (Nat.le_refl _))

theorem limit (x : State) : Supremum kernel payoff x (numerator x) 3 := by
  apply eventual kernel numerator payoff unpaid 3 (by decide) harmonic splitAt x
  intro b
  refine ⟨b * unpaid x,?_⟩
  rw [tail]
  exact grows _

theorem result :
    Supremum kernel payoff wait 2 3 ∧ Supremum kernel payoff miss 0 3 ∧
    Supremum kernel payoff win 3 3 :=
  ⟨limit wait,limit miss,limit win⟩

theorem wrong : ¬Supremum kernel payoff wait 1 1 := by
  intro h
  have atMost := (limit wait 2 3).mpr ((h 2 3).mp (by decide))
  exact (by decide : ¬ (2*3 < 3*numerator wait)) atMost

theorem deadline (n : Nat) :
    4^n*2 = 3 * (expectation (distribution kernel wait n) payoff).1 + 2 := by
  rw [exactValue]
  have h := (eigen kernel numerator _ harmonic n wait).symm.trans
    (separate kernel numerator payoff unpaid 3 splitAt n wait)
  rw [tail] at h
  exact h

end NyeStack.RetryUse
