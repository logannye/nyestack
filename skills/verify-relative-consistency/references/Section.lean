import Std

/- An explicit selector supplies data in every fiber, a stronger input than a
   proof of surjectivity. This exercise makes no claim about whether the
   partition principle implies the axiom of choice. -/
namespace FiberSection

universe u v
variable {A : Type u} {B : Type v} (f : A → B)
variable (pick : (b : B) → {a : A // f a = b})

def selected (b : B) : A := (pick b).val

theorem right_inverse : Function.RightInverse (selected f pick) f :=
  fun b => (pick b).property

theorem injective : Function.Injective (selected f pick) := by
  intro x y h
  exact (right_inverse f pick x).symm.trans ((congrArg f h).trans (right_inverse f pick y))

-- Negation is a surjection with its own right inverse. The identity map
-- injects in the reverse direction but fails to undo that same surjection.
theorem separation :
    Function.Surjective Bool.not ∧
    Function.Injective (id : Bool → Bool) ∧
    ¬ Function.RightInverse id Bool.not ∧
    Function.RightInverse Bool.not Bool.not := by
  have undo : Function.RightInverse Bool.not Bool.not := by
    intro b
    cases b <;> rfl
  refine ⟨fun b => ⟨Bool.not b, undo b⟩, fun _ _ h => h, ?_, undo⟩
  intro h
  exact Bool.noConfusion (h false)

end FiberSection

#print axioms FiberSection.right_inverse
#print axioms FiberSection.injective
#print axioms FiberSection.separation
