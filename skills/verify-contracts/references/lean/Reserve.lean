import Std

/-! A pure reservation decision for checking admission and accounting together.
A separate service would also need to commit this decision atomically. -/

/-- Return remaining capacity on acceptance, including when the request uses all of it. -/
def reserve (free requested : Nat) : Option Nat :=
  if requested ≤ free then some (free - requested) else none

/-- Specify every successful decision and its balance. This rules out an always-reject implementation. -/
theorem reserve_exact (free requested remaining : Nat) :
    reserve free requested = some remaining ↔ requested ≤ free ∧ remaining + requested = free := by
  by_cases fits : requested ≤ free
  · simp [reserve, fits]
    omega
  · simp [reserve, fits]

/-- Exercise the inclusive boundary on a concrete allowed request. -/
example : reserve 3 3 = some 0 := by decide

#print axioms reserve_exact
