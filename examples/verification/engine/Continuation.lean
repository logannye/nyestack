/-! A standalone continuation that works for any signed proposition in the receiving theory. -/
namespace Continuation

def Result (P : Prop) := ∀ Q : Prop, (P → Q) → Q

theorem transfer (P : Prop) (h : P) : Result P :=
  fun _ k => k h

theorem recover (P : Prop) (h : Result P) : P :=
  h P (fun p => p)

end Continuation
