namespace Regulation

variable {X Y U : Type} [DecidableEq Y]

def check (states : List X) (labels : List Y) (actions : List U)
    (observe : X → Y) (allows : X → U → Bool) : Bool :=
  labels.all fun y =>
    actions.any fun u =>
      states.all fun x => decide (observe x ≠ y) || allows x u

theorem commonAction (states : List X) (labels : List Y) (actions : List U)
    (observe : X → Y) (allows : X → U → Bool) :
    check states labels actions observe allows = true ↔
      ∀ y ∈ labels, ∃ u ∈ actions, ∀ x ∈ states, observe x = y → allows x u = true := by
  simp only [check, List.all_eq_true, List.any_eq_true, Bool.or_eq_true, decide_eq_true_eq]
  constructor
  · intro h y hy
    obtain ⟨u, hu, works⟩ := h y hy
    exact ⟨u, hu, fun x hx he => (works x hx).resolve_left (fun hn => hn he)⟩
  · intro h y hy
    obtain ⟨u, hu, works⟩ := h y hy
    refine ⟨u, hu, ?_⟩
    intro x hx
    by_cases he : observe x = y
    · exact Or.inr (works x hx he)
    · exact Or.inl he

theorem policy (states : List X) (labels : List Y) (actions : List U)
    (observe : X → Y) (allows : X → U → Bool) :
    check states labels actions observe allows = true ↔
      ∃ rule : {y // y ∈ labels} → U, ∀ y, rule y ∈ actions ∧
        ∀ x ∈ states, observe x = y.val → allows x (rule y) = true := by
  rw [commonAction]
  constructor
  · intro h
    exact ⟨fun y => Classical.choose (h y.val y.property),
      fun y => Classical.choose_spec (h y.val y.property)⟩
  · rintro ⟨rule, h⟩ y hy
    exact ⟨rule ⟨y, hy⟩, h ⟨y, hy⟩⟩

omit [DecidableEq Y] in
theorem obstruction (observe : X → Y) (allows : X → U → Bool)
    (xs : List X) (y : Y)
    (blocks : ∀ u, ∃ x ∈ xs, observe x = y ∧ allows x u = false) :
    ¬ ∃ rule : Y → U, ∀ x ∈ xs, allows x (rule (observe x)) = true := by
  rintro ⟨rule, h⟩
  obtain ⟨x, hx, he, denied⟩ := blocks (rule y)
  have ok := h x hx
  rw [he, denied] at ok
  contradiction

end Regulation

#print axioms Regulation.commonAction
#print axioms Regulation.policy
#print axioms Regulation.obstruction
