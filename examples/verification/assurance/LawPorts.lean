import Capability

/-! A propositional view of a checker at a particular candidate. This view
    intentionally forgets computational content. For data-valued witnesses
    keep the original Spec.Answer or use Rule with the original evidence type. -/
namespace NyeStack.Assurance
universe u v w

abbrev Holds (p : Prop) := PLift p
abbrev Law := Rule.{0,0,0} Prop Holds

def fact {p : Prop} (e : p) : Law where
  Slot := Empty
  need := Empty.elim
  gives := p
  assemble _ := ⟨e⟩

def implication {p q : Prop} (f : p → q) : Law where
  Slot := Unit
  need _ := p
  gives := q
  assemble h := ⟨f (h ()).down⟩

def both {p q r : Prop} (f : p → q → r) : Law where
  Slot := Bool
  need b := if b then q else p
  gives := r
  assemble h := ⟨f (h false).down (h true).down⟩

/-- The checker determines the conclusion. The caller cannot use a result
    on a different request or omit the admissibility premise. -/
def validation {S : Spec.{u,v}} (c : Spec.Checker.{u,v,w} S) (x : S.Input) (y : S.Out x)
    (a : c.Witness x y) : Law := both (c.sound x y a)

theorem needs {S : Spec} (c : S.Checker) (x : S.Input) (y : S.Out x)
    (a : c.Witness x y) :
    (∀ i, (validation c x y a).need i) ↔ S.pre x ∧ c.test x y a = true := by
  constructor
  · exact fun h => ⟨h false,h true⟩
  · rintro ⟨p,q⟩ i
    change Bool at i
    cases i
    · exact p
    · exact q

/-- A closed parent requires a successful application at every port.
    The proof works for an arbitrary index type, including infinite arity. -/
theorem discharge {J : Type u} {E : J → Type v} (r : Rule J E)
    (p : J → Prop) (sound : (j : J) → E j → p j)
    (a : ∀ i, E (r.need i)) : p r.gives :=
  sound _ (r.assemble a)

theorem recover (r : Law) (a : ∀ i, r.need i) : r.gives :=
  (r.assemble fun i => ⟨a i⟩).down

/-- A failed port tells the caller exactly which proof remains missing.
    It says nothing about other routes to the same conclusion. -/
theorem blocked (r : Law) (i : r.Slot) (h : ¬ r.need i) : ¬ ∀ j, r.need j :=
  fun a => h (a i)

theorem afterPlug (r : Law) (s : r.Slot → Law) (eq : ∀ i, (s i).gives = r.need i)
    (a : ∀ i j, (s i).need j) : r.gives :=
  recover (r.plug s eq) (fun ij => a ij.1 ij.2)

end NyeStack.Assurance
