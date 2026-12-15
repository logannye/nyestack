import Init

/- An exact obstruction to deterministic moment closure on a finite family.
Each list element is the velocity of one particle of unit mass. -/
namespace Kinetic

def measured (v : List Int) : Nat × Int × Int :=
  (v.length, v.sum, (v.map fun x => x*x).sum)

def flux (v : List Int) : Int :=
  (v.map fun x => x*x*x).sum

def left : List Int := [-2,-2,-2,-2,-2,2,2,2,2,2]
def right : List Int := [-1,-1,-1,-1,-1,-1,-1,-1,4,4]

theorem sameData : measured left = (10,0,40) ∧ measured right = (10,0,40) :=
  by decide

theorem differentFlux : flux left = 0 ∧ flux right = 120 := by decide

/-- No function of the three measured sums gives the cubic sum even on
the single fiber of all ten-particle lists with these measurements. -/
theorem obstruction :
    ¬ ∃ f : Nat × Int × Int → Int, ∀ v : List Int, measured v = (10,0,40) →
       f (measured v) = flux v := by
  intro h
  obtain ⟨f, exactOnFiber⟩ := h
  have equal := congrArg f (sameData.left.trans sameData.right.symm)
  have impossible : (0 : Int) = 120 :=
    differentFlux.left.symm.trans ((exactOnFiber left sameData.left).symm.trans
      (equal.trans ((exactOnFiber right sameData.right).trans differentFlux.right)))
  exact absurd impossible (by decide)

/-- On a restricted two-velocity support the third moment is determined. -/
theorem restricted (v : List Int) (h : ∀ x ∈ v, x = -2 ∨ x = 2) :
    flux v = 4 * v.sum := by
  induction v with
  | nil => rfl
  | cons x xs ih =>
    have hx : x*x*x = 4*x := by
      cases h x (List.Mem.head xs) with
      | inl hx => subst x; decide
      | inr hx => subst x; decide
    have ht := ih (fun y hy => h y (List.Mem.tail x hy))
    change x*x*x + flux xs = 4 * (x + xs.sum)
    calc
      x*x*x + flux xs = 4*x + flux xs := congrArg (fun a => a + flux xs) hx
      _ = 4*x + 4*xs.sum := congrArg (fun b => 4*x + b) ht
      _ = 4 * (x + xs.sum) := (Int.mul_add 4 x xs.sum).symm

end Kinetic

#print axioms Kinetic.sameData
#print axioms Kinetic.differentFlux
#print axioms Kinetic.obstruction
#print axioms Kinetic.restricted
