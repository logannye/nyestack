import Ownership
import Lifetime
import Budget
import VectorTail

/-! A receiver checks the worker before and after a cancellation.
The premises describe one serial history and one initialized buffer. -/
namespace NyeStack.AllocationUse
set_option genInjectivity false

open Ownership
theorem grants :
    balance 2 (process 11 2 [9,1]) ≤ 11 ∧
    process 11 2 [9,1] = [⟨9,true⟩,⟨1,false⟩] :=
  ⟨(reconcile (decisions 11 2 _ (by decide))).1,rfl⟩

theorem readback (key : Nat → Nat) (snapshot : List Nat) (pages : List (List Nat))
    (h : Pages key snapshot pages) (s cap : Nat) :
    process cap s (flatten pages) = process cap s snapshot :=
  congrArg (process cap s) (pagination h)

theorem delivered (seen : Nat → Bool)
    (coherence : Coherent ⟨true,fun t => decide (0 < t),fun _ => true⟩ seen)
    (n : Nat) : seen (n+1) = true :=
  publication _ seen coherence (n+1) rfl (decide_eq_true (Nat.succ_pos n)) rfl

theorem reduced : ∃ t, Enabled importStep 0 [true,false,false,false] t ∧ duplicate t = some 9 :=
  (reduction importStep duplicate 0 [true,false,false,false] 9).mp rfl

open Lifetime
theorem drainedRead :
    (∃ o n a, Trace 6 start [.borrow 0,.cancel] (.live o n a) ∧ a 0 = true ∧
      2+4 ≤ 6 ∧ 2+4 ≤ 8) ∧ Op.done 0 ∈ [Op.cancel,.read 0 2 4,.done 0,.release] :=
  ⟨safety (cap := 8) (before := [.borrow 0,.cancel]) (after := [.done 0,.release])
    (by decide) 0 2 4 canceled,
   released (before := []) canceled⟩

theorem unload :
    Budget.sum Budget.Slot.live [Budget.tail] ≤ 11 ∧
    Budget.sum Budget.Slot.held [Budget.tail] = 2 :=
  ⟨Budget.capLive Budget.returnFirst,rfl⟩

theorem addresses (i : Nat) (inRange : i < 6) :
    ∃ b j, VectorTail.enabled 6 4 b j = true ∧ VectorTail.address 4 b j = i ∧
      ∀ c k, VectorTail.Writes 6 4 c k i → b = c ∧ j = k := by
  obtain ⟨b,j,w,only⟩ := (VectorTail.once 6 4 i (by decide)).mp inRange
  exact ⟨b,j,(VectorTail.guard _ _ _ _).mpr (w.2.1.symm ▸ w),w.2.1,only⟩

end NyeStack.AllocationUse
