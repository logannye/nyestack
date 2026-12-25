import BooleanProblem
import Capability

-- Exhaustive case splits keep generated matchers independent of choice.
set_option backward.match.sparseCases false

namespace NyeStack.CNF.Resolution

structure Step where
  left : Nat
  right : Nat
  pivot : Literal

def opposite (p : Literal) : Literal := (p.1,!p.2)
def remove (p : Literal) (x : Clause) : Clause := x.filter fun q => decide (q ≠ p)
def combine (p : Literal) (x y : Clause) := remove p x ++ remove (opposite p) y

theorem keep {v : Assignment} {p : Literal} {x : Clause}
    (bad : v p.1 ≠ p.2) (ok : holds v x) : holds v (remove p x) := by
  obtain ⟨q,m,h⟩ := ok
  have ne : q ≠ p := fun eq => bad (eq ▸ h)
  exact ⟨q,List.mem_filter.mpr ⟨m,decide_eq_true ne⟩,h⟩

theorem soundStep {v : Assignment} (p : Literal) {x y : Clause}
    (a : holds v x) (b : holds v y) : holds v (combine p x y) := by
  by_cases h : v p.1 = p.2
  · have no : v (opposite p).1 ≠ (opposite p).2 := by simp [opposite,h]
    obtain ⟨q,m,e⟩ := keep no b
    exact ⟨q,List.mem_append.mpr (.inr m),e⟩
  · obtain ⟨q,m,e⟩ := keep h a
    exact ⟨q,List.mem_append.mpr (.inl m),e⟩

/-- References are one-based. Appending only after both lookups rejects forward references. -/
def atIndex (f : Formula) : Nat → Option Clause
  | 0 => none
  | n+1 => (f.drop n).head?

theorem read {v : Assignment} {f : Formula} {i x}
    (h : satisfies v f) (e : atIndex f i = some x) : holds v x := by
  cases i with
  | zero => cases e
  | succ i => exact h x (List.mem_of_mem_drop (i := i) (List.mem_of_mem_head? e))

local instance directNatEquality : LawfulBEq Nat where
  rfl {a} := by
    induction a with
    | zero => rfl
    | succ a ih => exact ih
  eq_of_beq := Nat.eq_of_beq_eq_true

def replay (f : Formula) : List Step → Bool
  | [] => decide ([] ∈ f)
  | s :: tail =>
    match atIndex f s.left, atIndex f s.right with
    | some x, some y =>
      decide (s.pivot ∈ x) && decide (opposite s.pivot ∈ y) &&
        replay (f ++ [combine s.pivot x y]) tail
    | _, _ => false

theorem sound {f : Formula} {steps : List Step} (ok : replay f steps = true) : Unsat f := by
  intro v sat
  induction steps generalizing f with
  | nil =>
    obtain ⟨_,m,_⟩ := sat [] (of_decide_eq_true ok)
    cases m
  | cons s ss ih =>
    rw [replay] at ok
    split at ok
    · rename_i x y a b
      apply ih (Bool.and_eq_true _ _ |>.mp ok).2
      intro c m
      rcases List.mem_append.mp m with old | fresh
      · exact sat c old
      · rw [List.mem_singleton.mp fresh]
        exact soundStep _ (read sat a) (read sat b)
    · cases ok

def refutation : Spec where
  Input := Formula
  pre _ := True
  Out _ := Unit
  post f _ := Unsat f

def checker : refutation.Checker where
  Witness _ _ := List Step
  test f _ := replay f
  sound _ _ _ _ := sound

open Triangle
def five : List Step :=
  [⟨1,4,pos 2⟩,⟨7,5,neg 3⟩,⟨2,3,neg 2⟩,⟨9,6,pos 3⟩,⟨8,10,pos 1⟩]

theorem accepted : replay formula five = true := by decide
theorem contradiction : Unsat formula := sound accepted
theorem independentSet : ∀ x, ¬ legal x :=
  exclude legal encode (fun x => (exactEncoding x).mpr) contradiction

theorem wrongInput : replay relaxed five = false ∧ replay formula (five.take 4) = false ∧
    replay formula [⟨1,7,pos 2⟩] = false := by decide
end NyeStack.CNF.Resolution
