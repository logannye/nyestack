namespace Viability

variable {S A : Type}

def survive (safe : S → Prop) (step : S → A → S → Prop) : Nat → S → Prop
  | 0, x => safe x
  | h + 1, x => safe x ∧ ∃ a, (∃ y, step x a y) ∧ ∀ y, step x a y → survive safe step h y

def closed (safe : S → Prop) (step : S → A → S → Prop) (inside : S → Bool) (pick : S → A) :=
  ∀ x, inside x → safe x ∧ (∃ y, step x (pick x) y) ∧ ∀ y, step x (pick x) y → inside y

def descends (safe : S → Prop) (step : S → A → S → Prop) (inside : S → Bool) (rank : S → Nat) :=
  ∀ x, ¬ inside x → safe x → ∀ a, (∃ y, step x a y) →
    ∃ y, step x a y ∧ ¬ inside y ∧ rank y < rank x

theorem exclusion (safe : S → Prop) (step : S → A → S → Prop)
    (inside : S → Bool) (rank : S → Nat)
    (bad : descends safe step inside rank)
    (moves : ∀ x, ∃ a y, step x a y)
    (h : Nat) (x : S) (out : ¬ inside x) (limit : rank x ≤ h) : ¬ survive safe step h x := by
  induction h generalizing x with
  | zero =>
    intro ok
    obtain ⟨a, enabled⟩ := moves x
    obtain ⟨y, _, _, lt⟩ := bad x out ok a enabled
    exact Nat.not_lt_zero _ (Nat.lt_of_lt_of_le lt limit)
  | succ h ih =>
    intro ok
    obtain ⟨hx, a, enabled, keep⟩ := ok
    obtain ⟨y, edge, outside, lt⟩ := bad x out hx a enabled
    exact ih y outside (Nat.le_of_lt_succ (Nat.lt_of_lt_of_le lt limit)) (keep y edge)

theorem exactKernel (safe : S → Prop) (step : S → A → S → Prop)
    (inside : S → Bool) (pick : S → A) (rank : S → Nat)
    (good : closed safe step inside pick) (bad : descends safe step inside rank)
    (moves : ∀ x, ∃ a y, step x a y) (x : S) :
    inside x ↔ ∀ h, survive safe step h x := by
  constructor
  · intro hx h
    induction h generalizing x with
    | zero => exact (good x hx).1
    | succ h ih =>
      obtain ⟨ok, enabled, keep⟩ := good x hx
      exact ⟨ok, pick x, enabled, fun y edge => ih y (keep y edge)⟩
  · intro can
    by_cases hx : inside x
    · exact hx
    · exact False.elim (exclusion safe step inside rank bad moves (rank x) x hx (Nat.le_refl _) (can _))

#print axioms exclusion
#print axioms exactKernel

end Viability
