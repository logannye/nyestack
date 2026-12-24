/-!
The forecasts, measurements on reserved scales and tolerance share
one exact unit. A fit comparison may choose among passing forecasts.
Its ranking cannot qualify a forecast that fails at a reserved scale.
-/
namespace NyeStack.ScaleHold
set_option genInjectivity false

abbrev Forecast := Nat → Nat
abbrev Record := List (Nat × Nat)
def Within (f : Forecast) (tol s y : Nat) := f s ≤ y + tol ∧ y ≤ f s + tol

def passes (f : Forecast) (tol : Nat) : Record → Bool
  | [] => true
  | (s,y)::xs => if f s ≤ y+tol then
      if y ≤ f s+tol then passes f tol xs else false
    else false

theorem exactly (f : Forecast) (tol : Nat) (xs : Record) :
    passes f tol xs = true ↔ ∀ s y, (s,y) ∈ xs → Within f tol s y := by
  induction xs with
  | nil =>
    constructor
    · intro _ _ _ m; cases m
    · intro _; rfl
  | cons r xs ih =>
    obtain ⟨s,y⟩ := r
    constructor
    · intro h t z m
      rw [passes] at h
      split at h
      · rename_i a
        split at h
        · rename_i b
          cases m with
          | head => exact ⟨a,b⟩
          | tail _ q => exact ih.mp h _ _ q
        · cases h
      · cases h
    · intro h
      obtain ⟨a,b⟩ := h s y (.head _)
      rw [passes]
      split <;> try split
      all_goals first | exact ih.mpr (fun t z m => h t z (.tail _ m)) |
        exact False.elim ((by assumption : ¬ y ≤ f s + tol) b) |
        exact False.elim ((by assumption : ¬ f s ≤ y + tol) a)

def choose (best next : Forecast) (tol : Nat) (xs : Record) : Option Bool :=
  match xs with
  | [] => none
  | _ :: _ => if passes best tol xs then some true else if passes next tol xs then some false else none

def selected (best next : Forecast) (v : Bool) := if v then best else next

theorem eligible (best next : Forecast) (tol : Nat) (xs : Record)
    (v : Bool) (ok : choose best next tol xs = some v) :
    xs ≠ [] ∧ ∀ s y, (s,y) ∈ xs → Within (selected best next v) tol s y := by
  cases xs with
  | nil => cases ok
  | cons r xs =>
    refine ⟨(by intro h; cases h),(exactly _ _ _).mp ?_⟩
    change (if passes best tol (r :: xs) then some true else
      if passes next tol (r :: xs) then some false else none) = some v at ok
    split at ok
    · rename_i h; cases ok; exact h
    · split at ok
      · rename_i h; cases ok; exact h
      · cases ok

/-- Scale indices here are square roots of the work multipliers.
    The grid of 8,000 ticks per loss unit is exact at 1, 2, 4 and 8. -/
def rootLoss (s : Nat) := 24000 / s
def floorLoss (s : Nat) := 8000 + 16000 / (s*s)
def fit : Record := [(1,24000),(2,12000)]
def reserve : Record := [(4,7520)]

theorem hold :
    passes rootLoss 0 fit = true ∧ passes floorLoss 0 fit = true ∧
    rootLoss 8 < 4000 ∧ 4000 < floorLoss 8 ∧
    floorLoss 4 - 7520 < 7520 - rootLoss 4 ∧
    choose floorLoss rootLoss 800 reserve = none ∧
    choose rootLoss floorLoss 800 reserve = none :=
  ⟨rfl,rfl,by decide,by decide,by decide,rfl,rfl⟩

end NyeStack.ScaleHold
