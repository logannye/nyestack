import SampledLoop
/-!
Connect exact input observations to a run. Scaling the initial tick
grid by 2^n gives a realizable nonzero trajectory for every n.
-/
namespace NyeStack.LoopUse
set_option genInjectivity false
open PlantProbe SampledLoop

def data (p : Plant) :=
  fits p (2,0) (0,2) (1,0) 2 ∧ fits p (0,0) (2,0) (2,0) 2

theorem calibratedDecay (p : Plant) (h : data p)
    {n : Nat} {x y : Pair} (steps : Run p 2 n x y)
    (r s : Nat) (a : Magnitude x r) (b : Magnitude y s) :
    2^n * s = 1^n * r := by
  have k : p = ⟨3,2⟩ := (determine p 2 1 2 (by decide)).mp h
  have diff : feedback p 1 := k.symm ▸ (show feedback ⟨3,2⟩ 1 from rfl)
  exact iterated p 2 1 diff steps r s a b

theorem realized (n r : Nat) : Run ⟨3,2⟩ 2 n (2^n*r,0) (r,0) := by
  induction n with
  | zero =>
    rw [Nat.pow_zero,Nat.mul_comm 1,Nat.mul_one]
    exact .nil _
  | succ n ih =>
    refine .cons ((close ⟨3,2⟩ 2 1 rfl _ _).mpr ?_) ih
    change 1*(2^(n+1)*r) + 0 = 0 + 2*(2^n*r)
    rw [Nat.mul_comm 1,Nat.mul_one,Nat.zero_add,Nat.pow_succ,Nat.mul_comm (2^n),Weighted.regroup]
    rfl

theorem exampleRun :
    data ⟨3,2⟩ ∧ Run ⟨3,2⟩ 2 3 (24,0) (3,0) ∧ (2:Nat)^3*3=1^3*24 :=
  ⟨calibrated,realized 3 3,calibratedDecay _ calibrated (realized 3 3) 24 3 (.inl rfl) (.inl rfl)⟩

theorem delayed :
    data ⟨3,2⟩ ∧ Closed ⟨3,2⟩ 2 (2,0) (0,2) (5,0) ∧ (2:Nat)*5 ≠ 1*2 :=
  ⟨calibrated,late.1,by decide⟩

end NyeStack.LoopUse
