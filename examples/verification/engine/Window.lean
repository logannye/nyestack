import Observation
import Retained

/-! A practical decoder, a specification change, and an obstruction
that cannot be recognized from pairs alone. -/
namespace NyeStack.Window
open Observation Retained
set_option genInjectivity false

def well (xs : List Event) := ∀ e ∈ xs, 0 < e.revision

def pointQuery (k : Nat) (suffix : List Event) :=
  exactTask well (lookupAt k) (fun xs => ((xs ++ suffix).foldl next empty) k)

def continueAt (k : Nat) (suffix : List Event) : Decoder (pointQuery k suffix) where
  run := fun saved => suffix.foldl (select k) saved
  valid xs _ := (resume k xs suffix).symm

theorem answer (k : Nat) (xs ys : List Event) (h : well xs) :
    (continueAt k ys).run (lookupAt k xs) = ((xs ++ ys).foldl next empty) k :=
  (continueAt k ys).valid xs h

def missing :=
  exactTask well (fun xs => (lookupAt 1 xs).2)
    (fun xs => (lookupAt 1 (xs ++ [old])).2)

theorem block : ¬∃ f, Works missing f := by
  have a : well [remove] := by
    intro e he
    cases he with
    | head => exact Nat.zero_lt_succ _
    | tail _ nope => cases nope
  have b : well [] := fun _ m => nomatch m
  exact separate (valid := well) (measure := fun xs => (lookupAt 1 xs).2)
    (want := fun xs => (lookupAt 1 (xs ++ [old])).2) [remove] [] a b lost.1 lost.2

/-- A late update for a different key cannot be answered from the first key. -/
theorem changedKey : ¬ ∃ f, Works
    (exactTask well (lookupAt 2) (fun xs => (lookupAt 1 xs).2)) f := by
  apply separate [old] []
  · intro e m
    cases m with
    | head => exact Nat.zero_lt_succ _
    | tail _ n => cases n
  · intro e m; cases m
  · rfl
  · intro h; cases h

inductive Need where | a | b | c
open Need

def dispatch : Task Need Unit Need :=
  ⟨fun _ => True, fun _ => (), fun x u => x ≠ u⟩

theorem everyPair (x y : Need) : ∃ u, dispatch.accepts x u ∧ dispatch.accepts y u := by
  change ∃ u, x ≠ u ∧ y ≠ u
  cases x <;> cases y <;>
    solve
    | refine ⟨a,?_,?_⟩ <;> intro h <;> cases h
    | refine ⟨b,?_,?_⟩ <;> intro h <;> cases h
    | refine ⟨c,?_,?_⟩ <;> intro h <;> cases h

theorem wholeClass : ¬ ∃ r, Works dispatch r :=
  opponents dispatch () (fun u => ⟨u,trivial,rfl,fun h => h rfl⟩)

def informed : Task Need Need Need := {dispatch with see := id}

def shift : Need → Need
  | a => b
  | b => c
  | c => a

def solved : Decoder informed where
  run := shift
  valid x _ := by
    change x ≠ shift x
    cases x <;> intro bad <;> cases bad

theorem dispatchable (x : Need) : informed.accepts x (solved.run x) :=
  solved.valid x trivial

end NyeStack.Window
