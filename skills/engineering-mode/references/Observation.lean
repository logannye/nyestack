/-!
The recipient fixes the hidden domain, view and acceptable answers.
A rule must work throughout each fiber. Existence, synthesis and
impossibility are different outputs.
-/
namespace NyeStack.Observation
set_option genInjectivity false

structure Task (X M U : Type) where
  allowed : X → Prop
  see : X → M
  accepts : X → U → Prop

variable {X M N U V : Type} (p : Task X M U)

def Works (rule : M → U) : Prop :=
  ∀ x, p.allowed x → p.accepts x (rule (p.see x))

structure Decoder where
  run : M → U
  valid : Works p run

def Common (m : M) (u : U) : Prop :=
  ∀ x, p.allowed x → p.see x = m → p.accepts x u

theorem entire (rule : M → U) :
    Works p rule ↔ ∀ m, Common p m (rule m) := by
  exact ⟨fun h _ x hx e => e ▸ h x hx, fun h x hx => h _ x hx rfl⟩

theorem obstruction (m : M) (blocked : ∀ u, ¬Common p m u) : ¬ ∃ r, Works p r :=
  fun ⟨r,h⟩ => blocked (r m) ((entire p r).mp h m)

/-- A concrete realization defeats each candidate action, possibly at a different state. -/
theorem opponents (m : M)
    (h : ∀ u, ∃ x, p.allowed x ∧ p.see x = m ∧ ¬p.accepts x u) :
    ¬ ∃ r, Works p r := by
  apply obstruction p m
  intro u good
  obtain ⟨x,a,e,bad⟩ := h u
  exact bad (good x a e)

def exactTask (valid : X → Prop) (measure : X → M) (want : X → U) : Task X M U :=
  ⟨valid,measure,fun x u => u = want x⟩

theorem separate {valid : X → Prop} {measure : X → M} {want : X → U}
    (x y : X) (a : valid x) (b : valid y) (same : measure x = measure y)
    (diff : want x ≠ want y) :
    ¬ ∃ r, Works (exactTask valid measure want) r :=
  fun ⟨r,h⟩ => diff ((Eq.symm (h x a)).trans ((congrArg r same).trans (h y b)))

/-- Refinement need only reproduce the old reading on valid states. -/
def refineView (d : Decoder p) (more : X → N) (forget : N → M)
    (h : ∀ x, p.allowed x → forget (more x) = p.see x) :
    Decoder {p with see := more} where
  run n := d.run (forget n)
  valid x a := by
    change p.accepts x (d.run (forget (more x)))
    rw [h x a]
    exact d.valid x a

def followedBy (d : Decoder p) (q : Task X U V) (e : Decoder q)
    (domain : ∀ x, p.allowed x → q.allowed x)
    (link : ∀ x u, p.allowed x → p.accepts x u → u = q.see x) :
    Decoder (Task.mk p.allowed p.see q.accepts) where
  run m := e.run (d.run m)
  valid x a := by
    change q.accepts x (e.run (d.run (p.see x)))
    rw [link x _ a (d.valid x a)]
    exact e.valid x (domain x a)

/-- Coverage of the fiber and faithfulness of the tests are explicit.
No finite sample of a larger class suffices. -/
structure Menu where
  actions : List U
  cover : ∀ u, u ∈ actions
  test : M → U → Bool
  sound : ∀ m u, test m u = true ↔ Common p m u

def first (test : U → Bool) : List U → Option U
  | [] => none
  | a :: xs => if test a then some a else first test xs

theorem chosen (test : U → Bool) (xs : List U) (u : U) (h : first test xs = some u) :
    u ∈ xs ∧ test u = true := by
  induction xs with
  | nil => cases h
  | cons a ys ih =>
    cases e : test a with
    | true =>
      rw [first,e] at h
      cases h
      exact ⟨.head _,e⟩
    | false =>
      rw [first,e] at h
      exact ⟨.tail _ (ih h).1,(ih h).2⟩

theorem noneLeft (test : U → Bool) (xs : List U) (h : first test xs = none) :
    ∀ u ∈ xs, test u ≠ true := by
  induction xs with
  | nil => intro u mem; cases mem
  | cons a ys ih =>
    cases e : test a with
    | true =>
      rw [first,e] at h
      cases h
    | false =>
      rw [first,e] at h
      intro u m
      cases m with
      | head => exact fun ok => Bool.false_ne_true (e.symm.trans ok)
      | tail _ rest => exact ih h u rest

def solve (menu : Menu p) (m : M) : Option U := first (menu.test m) menu.actions

theorem rejects (menu : Menu p) (m : M) (h : solve p menu m = none) :
    ¬ ∃ rule, Works p rule :=
  obstruction p m (fun u ok =>
    noneLeft _ _ h u (menu.cover u) ((menu.sound m u).mpr ok))

/-- The supplied fallback is only inspected off the successful domain.
A constructive witness is returned, with no appeal to choice. -/
def synthesize (menu : Menu p) (defaultValue : U)
    (total : ∀ x, p.allowed x → solve p menu (p.see x) ≠ none) : Decoder p where
  run m := (solve p menu m).getD defaultValue
  valid x a := by
    change p.accepts x ((solve p menu (p.see x)).getD defaultValue)
    cases e : solve p menu (p.see x) with
    | none => exact False.elim (total x a e)
    | some u =>
      exact (menu.sound _ _).mp (chosen _ _ _ e).2 x a rfl

theorem complete (menu : Menu p) (rule : M → U) (ok : Works p rule) (m : M) :
    solve p menu m ≠ none := fun h => rejects p menu m h ⟨rule,ok⟩

end NyeStack.Observation
