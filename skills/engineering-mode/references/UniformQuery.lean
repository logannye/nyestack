import ProbeTree
/-! A single access policy must work before the oracle is chosen. -/
namespace NyeStack.UniformQuery
set_option genInjectivity false
open Ticks ProbeTree

def target (x : Bits) := x 0 || x 1
def query (i : Nat) : Tree := .ask i (.leaf false) (.leaf true)

theorem record (x : Bits) (i : Nat) : out x (query i) = x i := by
  change (if x i then true else false) = x i
  cases x i <;> rfl

theorem singleHit (i : Nat) (l : i < 2) : target (spike i) = true := by
  cases i with
  | zero => rfl
  | succ i =>
    have e := Nat.eq_zero_of_le_zero (Nat.le_of_lt_succ (Nat.lt_of_succ_lt_succ l))
    rw [e]
    rfl

theorem barrier (i : Nat) :
    ∃ x y : Bits, x i = y i ∧ target x ≠ target y := by
  obtain ⟨j,l,e⟩ := indistinguishable (query i) 2 (by exact Nat.lt_succ_self 1)
  rw [record,record] at e
  refine ⟨off,spike j,e,?_⟩
  rw [singleHit j l]
  exact fun w => Bool.noConfusion w

theorem uniform (i : Nat) (reply : Bool → Bool) :
    ¬∀ x : Bits, reply (x i) = target x := by
  obtain ⟨x,y,e,d⟩ := barrier i
  intro p
  exact d ((p x).symm.trans ((congrArg reply e).trans (p y)))

theorem reversal :
    (∀ x : Bits, ∃ i, ∃ reply : Bool → Bool, reply (x i) = target x) ∧
    ¬∃ i, ∃ reply : Bool → Bool, ∀ x : Bits, reply (x i) = target x := by
  refine ⟨fun x => ⟨0,fun _ => target x,rfl⟩,?_⟩
  rintro ⟨i,r,p⟩
  exact uniform i r p

theorem promise (x : Bits) (agree : x 0 = x 1) : x 0 = target x := by
  unfold target
  rw [← agree]
  cases x 0 <;> rfl

end NyeStack.UniformQuery
