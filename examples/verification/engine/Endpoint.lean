/-! A destination fixed independently of the selected proof and its history. -/
namespace Endpoint

def Input := ∀ n : Nat, n + 0 + 0 + 0 = n

def Result := ∀ (α : Type) (f : Nat → α) (n : Nat), f (n + 0 + 0 + 0) = f n

theorem transfer (h : Input) : Result :=
  fun _ f n => congrArg f (h n)

end Endpoint
