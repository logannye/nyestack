/-!
Fix controls -1, 0, 1 and two training sizes with a third reserved.
Each probability has denominator 3060. This clears all the model
fractions on the slope grid. Reflect the first cell around one half
to obtain the third. Loss below is the numerator of the squared
error sum. Dividing by the same number of cells preserves order.
-/
namespace NyeStack.Sweep
set_option genInjectivity false

inductive Slope | one | two | four
open Slope

def number : Slope → Nat
  | one => 1
  | two => 2
  | four => 4

inductive Family | smooth | scaling
open Family

def sizeFactor : Family → Nat → Nat
  | smooth, _ => 1
  | scaling, s => s

def forecast (f : Family) (s : Slope) (k : Nat) :=
  3060 / (2 * (1 + number s * sizeFactor f k))

def DistinctSize (k : Nat) := k=1 ∨ k=2 ∨ k=4

theorem exactGrid (f : Family) (s : Slope) (k : Nat) (h : DistinctSize k) :
    forecast f s k * (2 * (1 + number s * sizeFactor f k)) = 3060 := by
  rcases h with e|e|e <;> cases e <;> cases f <;> cases s <;> rfl

def square (a b : Nat) : Nat := ((a-b)+(b-a))^2
def loss (a b : Nat) := square a b + square (3060-a) (3060-b)

def train (f : Family) (s : Slope) :=
  loss (forecast f s 1) 306 + loss (forecast f s 2) 306

theorem strict (f : Family) (s : Slope) : s = four ∨ train f four < train f s := by
  cases f <;> cases s <;> first | exact Or.inl rfl | exact Or.inr (by decide)

theorem minimum (f : Family) (s : Slope) :
    train f four ≤ train f s ∧ (train f four = train f s → s = four) := by
  rcases strict f s with e|lt
  · cases e
    exact ⟨Nat.le_refl _,fun _ => rfl⟩
  · refine ⟨Nat.le_of_lt lt,?_⟩
    intro bad
    rw [bad] at lt
    exact False.elim (Nat.lt_irrefl _ lt)

def error (f : Family) (y : Nat) := loss (forecast f four 4) y

/- A protocol index can include direction and settling cutoff. -/
variable {I : Type}
def Robust (table : I → Nat) := ∀ i, error smooth (table i) < error scaling (table i)

theorem uniform (table : I → Nat) :
    Robust table ↔ ¬∃ i, error scaling (table i) ≤ error smooth (table i) := by
  constructor
  · rintro h ⟨i,bad⟩
    exact Nat.not_lt_of_ge bad (h i)
  · exact fun h i => Nat.lt_of_not_ge (fun bad => h ⟨i,bad⟩)

def flat (_ : Bool × Bool) := 306
def shifted (p : Bool × Bool) := if p.1 then 90 else 306

theorem values :
    error smooth 306 = 0 ∧ error scaling 306 = 93312 ∧
    error smooth 90 = 93312 ∧ error scaling 90 = 0 := ⟨rfl,rfl,rfl,rfl⟩

theorem allFour : Robust flat := by
  apply (uniform _).mpr
  rintro ⟨i,bad⟩
  unfold flat at bad
  rw [values.1,values.2.1] at bad
  exact (by decide : ¬ (93312:Nat) ≤ 0) bad

theorem reversal :
    error smooth (shifted (false,false)) < error scaling (shifted (false,false)) ∧
    error scaling (shifted (true,false)) < error smooth (shifted (true,false)) ∧
    ¬ Robust shifted :=
  ⟨by decide,by decide,fun h => (uniform _).mp h ⟨(true,false),by decide⟩⟩

end NyeStack.Sweep
