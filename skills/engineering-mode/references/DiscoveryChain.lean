namespace NyeStack.DiscoveryChain

universe u
variable {α : Type u}

/-- The empty list still requires the step between the two endpoints. -/
def Premises (R : α → α → Prop) (x : α) (middle : List α) (y : α) : Prop :=
  match middle with
  | [] => R x y
  | z :: rest => R x z ∧ Premises R z rest y

def check (R : α → α → Prop) [DecidableRel R] (x : α) (middle : List α) (y : α) : Bool :=
  match middle with
  | [] => decide (R x y)
  | z :: rest => decide (R x z) && check R z rest y

private theorem both {a b : Bool} : (a && b) = true ↔ a = true ∧ b = true := by
  cases a <;> cases b <;> decide

theorem correct (R : α → α → Prop) [DecidableRel R] (x : α) (middle : List α) (y : α) :
    check R x middle y = true ↔ Premises R x middle y := by
  induction middle generalizing x with
  | nil =>
    change decide (R x y) = true ↔ R x y
    exact ⟨of_decide_eq_true, decide_eq_true⟩
  | cons z _ ih =>
    exact both.trans (and_congr ⟨of_decide_eq_true, decide_eq_true⟩ (ih z))

theorem splice (R : α → α → Prop) (x : α) (left : List α) (z : α) (right : List α) (y : α) :
    Premises R x (left ++ z :: right) y ↔ Premises R x left z ∧ Premises R z right y := by
  induction left generalizing x with
  | nil => exact Iff.rfl
  | cons a _ ih => exact (and_congr Iff.rfl (ih a)).trans and_assoc.symm

/-- A step may translate to a different judgment, with its own extension law. -/
theorem realize (R S : α → α → Prop)
    (single : ∀ {a b}, R a b → S a b)
    (extend : ∀ {a b c}, R a b → S b c → S a c)
    {x : α} {middle : List α} {y : α} (h : Premises R x middle y) : S x y := by
  induction middle generalizing x with
  | nil => exact single h
  | cons _ _ ih => exact extend h.1 (ih h.2)

theorem sound (R : α → α → Prop) [DecidableRel R]
    (trans : ∀ {a b c}, R a b → R b c → R a c)
    {x : α} {middle : List α} {y : α} (h : check R x middle y = true) : R x y :=
  realize R R (fun h => h) trans ((correct R x middle y).mp h)

/-- Bind a replay to the original ordered witnesses even if a shortcut is valid. -/
def checkExact (R : α → α → Prop) [DecidableRel R] [DecidableEq α]
    (x : α) (expected actual : List α) (y : α) : Bool :=
  decide (actual = expected) && check R x actual y

theorem exact_iff (R : α → α → Prop) [DecidableRel R] [DecidableEq α]
    (x : α) (expected actual : List α) (y : α) :
    checkExact R x expected actual y = true ↔ actual = expected ∧ Premises R x actual y :=
  both.trans (and_congr ⟨of_decide_eq_true, decide_eq_true⟩ (correct R x actual y))

theorem reject (R : α → α → Prop) [DecidableRel R] [DecidableEq α]
    (x : α) (expected actual : List α) (y : α) (different : actual ≠ expected) :
    checkExact R x expected actual y = false := by
  cases e : checkExact R x expected actual y with
  | false => rfl
  | true => exact False.elim (different ((exact_iff R x expected actual y).mp e).1)

end NyeStack.DiscoveryChain
