import Capability

/-! A directed walk supplied as destination vertices, with separate edge IDs.
    Costs are unbounded naturals. No optimality or producer-completeness claim. -/
-- Exhaustive case splits keep generated matchers independent of choice.
set_option backward.match.sparseCases false

namespace NyeStack.Route

structure Edge where
  source : Nat
  dest : Nat
  cost : Nat
  deriving DecidableEq

structure Query where
  graph : List Edge
  start : Nat
  finish : Nat
  budget : Nat

inductive Walk (g : List Edge) (goal : Nat) : Nat → List Nat → List Nat → Nat → Prop where
  | stop : Walk g goal goal [] [] 0
  | step {i u v n k rest ids}
      (edge : (g.drop i).head? = some ⟨u,v,k⟩) (tail : Walk g goal v rest ids n) :
      Walk g goal u (v :: rest) (i :: ids) (k+n)

def cost (g : List Edge) (goal u : Nat) : List Nat → List Nat → Option Nat
  | [],[] => if u = goal then some 0 else none
  | v :: rest,i :: ids => do
    let a ← (g.drop i).head?
    if a.source = u ∧ a.dest = v then
      let tail ← cost g goal v rest ids
      return a.cost + tail
    else none
  | _,_ => none

theorem exactWalk {g : List Edge} {goal u n : Nat} {vs ids : List Nat} :
    cost g goal u vs ids = some n ↔ Walk g goal u vs ids n := by
  constructor
  · induction vs generalizing ids u n with
    | nil =>
      cases ids with
      | nil =>
        simp [cost]
        rintro rfl rfl
        exact .stop
      | cons => simp [cost]
    | cons v vs ih =>
      cases ids with
      | nil => simp [cost]
      | cons i ids =>
        cases e : (g.drop i).head? with
        | none => simp [cost,e]
        | some a =>
          rcases a with ⟨p,q,k⟩
          by_cases h : p = u ∧ q = v
          · rcases h with ⟨rfl,rfl⟩
            cases t : cost g goal q vs ids with
            | none => simp [cost,e,t]
            | some m =>
              simp [cost,e,t]
              intro h
              subst n
              exact .step e (ih t)
          · simp [cost,e,h]
  · intro h
    induction h with
    | stop => simp [cost]
    | step e _ ih => simp [cost,e,ih]

def spec : Spec where
  Input := Query
  pre _ := True
  Out _ := List Nat
  post q vs := ∃ ids n, Walk q.graph q.finish q.start vs ids n ∧ n ≤ q.budget

def verify (q : Query) (vs ids : List Nat) :=
  match cost q.graph q.finish q.start vs ids with
  | some n => decide (n ≤ q.budget)
  | none => false

def checker : spec.Checker where
  Witness _ _ := List Nat
  test := verify
  sound q vs ids _ h := by
    unfold verify at h
    split at h
    · exact ⟨ids,_,exactWalk.mp ‹_›,of_decide_eq_true h⟩
    · cases h

def trip (budget : Nat) : Query :=
  ⟨[⟨1,2,3⟩,⟨2,4,5⟩,⟨4,2,1⟩],1,4,budget⟩

theorem admitted : (checker.submit ⟨trip 8,trivial⟩ [2,4] [0,1]).isSome = true :=
  (Spec.Checker.exact _ _ _ _).mpr (by decide)

theorem controls :
    (checker.submit ⟨trip 7,trivial⟩ [2,4] [0,1]).isSome = false ∧
    verify (trip 8) [3,4] [0,1] = false ∧ verify (trip 8) [2,4] [0] = false ∧
    verify (trip 8) [2,4] [0,2] = false ∧ verify (trip 8) [2,4] [0,3] = false ∧
    verify (trip 8) [2] [0] = false := by decide
end NyeStack.Route
