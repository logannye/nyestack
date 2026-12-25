import Std

namespace NyeStack

structure Plan where
  generation : Nat
  digest : Nat
  required : List Nat

structure Receipt where
  generation : Nat
  digest : Nat
  passed : List Nat

def permits (p : Plan) (r : Receipt) : Bool :=
  (p.generation == r.generation) &&
  (p.digest == r.digest) &&
  p.required.all (fun check => r.passed.contains check)

theorem permits_exact (p : Plan) (r : Receipt) :
    permits p r = true ↔
      (p.generation = r.generation ∧ p.digest = r.digest) ∧
      ∀ check ∈ p.required, check ∈ r.passed := by
  letI : LawfulBEq Nat := { rfl := Nat.beq_refl _, eq_of_beq := Nat.eq_of_beq_eq_true }
  simp [permits]

example : permits ⟨2, 22, [1,2,2]⟩ ⟨2, 22, [2,3,1]⟩ = true := by decide
example : permits ⟨2, 22, [1,2]⟩ ⟨1, 22, [1,2]⟩ = false := by decide
example : permits ⟨2, 22, [1,2]⟩ ⟨2, 11, [1,2]⟩ = false := by decide
example : permits ⟨2, 22, [1,2]⟩ ⟨2, 22, [1]⟩ = false := by decide

#print axioms permits_exact
end NyeStack
