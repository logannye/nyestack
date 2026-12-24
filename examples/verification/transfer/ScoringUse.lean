import Adjudication
import UnitContrast

/-! A receiving comparison uses corrected counts on each task.
The panel owner supplies the adjudicated decisions and the common task weights.
Omitted tasks and repeated scoring cannot create a complete census. -/
namespace NyeStack.ScoringUse
set_option genInjectivity false
open Weighted UnitContrast Adjudication

structure Study where
  before : Nat → Panel
  after : Nat → Panel
  weight : Nat → Nat

def spec (s : Study) : Spec :=
  ⟨s.weight,fun j => integral actual (s.before j),fun j => integral actual (s.after j)⟩

def balanced (p : Panel) (v : Nat) :=
  integral reported p + integral missed p = v + integral extra p

def recheck (s : Study) (r : Row) :=
  balanced (s.before r.id) r.prev ∧ balanced (s.after r.id) r.next

def accept (s : Study) (n : Nat) (rows : List Row) (pair : Nat × Nat × Nat) :=
  report (spec s) n rows = some pair

theorem audit (s : Study) (n : Nat) (rows : List Row) (x : Nat × Nat × Nat)
    (h : accept s n rows x) :
    x = expected (spec s) n ∧ 0 < x.2.2 ∧ ∀ r, r ∈ rows → recheck s r := by
  have z := weighted _ _ _ _ h
  refine ⟨z.1,z.2,?_⟩
  have c : census (spec s) n rows = true := by
    unfold accept report at h
    cases e : census (spec s) n rows with
    | false => rw [e] at h; cases h
    | true => rfl
  clear h z
  induction rows generalizing n with
  | nil => exact fun _ m => nomatch m
  | cons a rows ih =>
    cases n with
    | zero => cases c
    | succ k =>
      have step : census (spec s) (k+1) (a::rows) =
          (if decide (a.id = k ∧ a.prev = (spec s).before k ∧ a.next = (spec s).after k)
           then census (spec s) k rows else false) := rfl
      rw [step] at c
      split at c
      · rename_i e
        obtain ⟨i,b,d⟩ := of_decide_eq_true e
        intro r m
        cases m with
        | head =>
          exact ⟨(correction _ _).mpr (by rw [i]; exact b),(correction _ _).mpr (by rw [i]; exact d)⟩
        | tail _ t => exact ih k c r t
      · cases c

def exchange : Study :=
  ⟨(fun | 0 => first | _+1 => second),(fun | 0 => second | _+1 => first),fun _ => 1⟩
def rows : List Row := [⟨1,17,14⟩,⟨0,14,17⟩]

theorem equalTotals :
    expected (spec exchange) 2 = (31,31,2) ∧ ∀ r, r ∈ rows → recheck exchange r := by
  have h := audit exchange 2 rows (31,31,2) rfl
  exact ⟨h.1.symm,h.2.2⟩

/-- Swapping the adjudicated counts across tasks leaves each correct total unchanged. -/
theorem aggregateOnly :
    14 + 17 = 31 ∧ 17 + 14 = 31 ∧
    report (spec exchange) 2 [⟨1,14,17⟩,⟨0,17,14⟩] = none := ⟨rfl,rfl,rfl⟩

end NyeStack.ScoringUse
