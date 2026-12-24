import Abstraction
import Erasure

/-! Connect a finite cut receipt to the least solution, then to a smaller proof of safety. -/
namespace NyeStack.Reachability
set_option genInjectivity false
open NyeStack.FixedPoints NyeStack.Abstraction NyeStack.Erasure

variable (rs : List Nat) (es : List Edge)

def next := step (fun x => x ∈ rs) (fun x y => (x,y) ∈ es)

theorem meaning (x : Nat) : Affected rs es x ↔ lfp (next rs es) x := by
  have introRule := leastClosed (next rs es) (stepMono _ _)
  constructor
  · exact least _ (fun v h => introRule v (.inl h))
      (fun e h known => introRule e.2 (.inr ⟨e.1,known,h⟩))
  · intro h
    apply h (Affected rs es)
    intro y k
    cases k with
    | inl m => exact .initial m
    | inr m =>
      obtain ⟨_,before,edge⟩ := m
      exact .through before edge

theorem receiver (trail : List Edge) (ok : certify rs es trail = true) (x : Nat) :
    x ∈ finish rs trail ↔ lfp (next rs es) x :=
  (correct rs es trail ok x).trans (meaning rs es x)

theorem untouched {Y : Type} (view : Nat → Y) (safe : Region Y)
    (start : ∀ x ∈ rs, safe (view x))
    (closedBlocks : ∀ e ∈ es, safe (view e.1) → safe (view e.2))
    (x : Nat) (outside : ¬safe (view x)) : ¬ Affected rs es x := by
  let c := project view
  have cover : Sub (best c (next rs es) safe) safe := by
    refine (c.adjoint (next rs es (c.gamma safe)) safe).mpr ?_
    intro y h
    cases h with
    | inl a => exact start y a
    | inr b =>
      obtain ⟨z,ok,e⟩ := b
      exact closedBlocks (z,y) e ok
  exact fun h => exclude c (next rs es) _ (bestSound c _) safe cover x outside
    ((meaning rs es x).mp h)

def block (x : Nat) := decide (x < 5)

theorem counter :
    ¬Affected [2] [(2,3),(3,2),(5,5)] 5 ∧
    block 2 = block 4 ∧ ¬Affected [2] [(2,3),(3,2),(5,5)] 4 := by
  have cover : ∀ e ∈ ([(2,3),(3,2),(5,5)] : List Edge),
      block e.1 = true → block e.2 = true := by
    intro e h
    cases h with
    | head => exact fun _ => rfl
    | tail _ h =>
      cases h with
      | head => exact fun _ => rfl
      | tail _ h =>
        cases h with
        | head => exact fun t => t
        | tail _ t => nomatch t
  refine ⟨untouched _ _ block (fun b => b = true) ?_ cover _ (by decide),rfl,?_⟩
  · intro x m
    cases m with
    | head => rfl
    | tail _ h => nomatch h
  · intro h
    have bad := (correct [2] [(2,3),(3,2),(5,5)] [(2,3)] (by decide) 4).mpr h
    exact Bool.false_ne_true ((found 4 _).mpr bad)

end NyeStack.Reachability
