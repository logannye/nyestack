"""Check the pre-port propositions as clients in the active environment. Keep their axiom reports separate."""

from hashlib import sha256

PROGRAM = """import Combined

namespace NyeStack.Continuity

theorem lookup {α : Type u} (xs : List α) (i : Nat) :
    (xs.drop i).head? = xs[i]? := List.head?_drop

open Accounting in
theorem chosen (r : Log) :
    r.chosen = (r.selection.bind fun i => r.attempts[i]?) := by
  simp only [Log.chosen, lookup]

open Accounting in
theorem exactSelection {g : Grade} {r : Log} (s : selected g r = true) :
    ∃ i a, r.selection = some i ∧ r.attempts[i]? = some a ∧
      a.result.isSome = true ∧ g r.key a = some true := by
  simpa only [lookup] using Accounting.exactSelection s

open Route in
theorem step {g : List Edge} {goal i u v n k rest ids}
    (edge : g[i]? = some ⟨u,v,k⟩) (tail : Walk g goal v rest ids n) :
    Walk g goal u (v :: rest) (i :: ids) (k+n) :=
  Walk.step (i := i) ((lookup g i).trans edge) tail

section
open Route

inductive IndexedWalk (g : List Edge) (goal : Nat) : Nat → List Nat → List Nat → Nat → Prop where
  | stop : IndexedWalk g goal goal [] [] 0
  | step {i u v n k rest ids}
      (edge : g[i]? = some ⟨u,v,k⟩) (tail : IndexedWalk g goal v rest ids n) :
      IndexedWalk g goal u (v :: rest) (i :: ids) (k+n)

def indexedCost (g : List Edge) (goal u : Nat) : List Nat → List Nat → Option Nat
  | [],[] => if u = goal then some 0 else none
  | v :: rest,i :: ids => do
    let a ← g[i]?
    if a.source = u ∧ a.dest = v then
      let tail ← indexedCost g goal v rest ids
      return a.cost + tail
    else none
  | _,_ => none

theorem walks {g : List Edge} {goal u n : Nat} {vs ids : List Nat} :
    IndexedWalk g goal u vs ids n ↔ Walk g goal u vs ids n := by
  constructor
  · intro h
    induction h with
    | stop => exact .stop
    | step edge _ ih => exact step edge ih
  · intro h
    induction h with
    | stop => exact .stop
    | step edge _ ih => exact .step (by simpa only [lookup] using edge) ih

theorem costs (g : List Edge) (goal u : Nat) (vs ids : List Nat) :
    indexedCost g goal u vs ids = cost g goal u vs ids := by
  induction vs generalizing u ids with
  | nil => cases ids <;> rfl
  | cons v rest ih =>
    cases ids with
    | nil => rfl
    | cons i ids => simp only [indexedCost, cost, lookup, ih]

end

open Bounds in
theorem rounding :
    verdict (499:Rat) 500 500 = .refine ∧ verdict (499:Rat) 499 500 = .reject ∧
    verdict (500:Rat) 500 500 = .accept := Bounds.rounding

theorem literals :
    (0 : Rat) = {num := 0} ∧ (1 : Rat) = {num := 1} ∧
    (2 : Rat) = {num := 2} ∧ (6 : Rat) = {num := 6} ∧
    (499 : Rat) = {num := 499} ∧ (500 : Rat) = {num := 500} :=
  ⟨rfl, rfl, rfl, rfl, rfl, rfl⟩

theorem equalFin {m : Nat} (x y : Fin m) : decide (x = y) = (x == y) := by
  by_cases h : x = y <;> simp [h]

open Sensing in
theorem moves {X : Type u} {m k : Nat} (G : Game X m k)
    (xs : List X) (o : Fin m) (a : Fin (k+1)) :
    G.after xs o a = ((xs.filter fun x => G.observe x == o).flatMap fun x => G.moves x a) := by
  simp only [Game.after, equalFin]

theorem goal (x : Fin 4) : Hitting.Trial.chain.target x = (x == 2) := equalFin x 2

open Hitting in
theorem choose {X : Type u} {d : Nat} (M : Model X d) (v : X → Nat) (x : X) :
    M.choose v x = (List.finRange (M.alternatives x+1)).maxOn
      (M.branch v x) (by simp [List.finRange_succ]) := rfl

open Cube Observatory in
theorem menu (v : Bits) :
    internalOnly v = ((read v).2 != 3 && better utility rush 0 v) := by
  by_cases h : (read v).2 = 3 <;> simp [internalOnly, h]

open Cube CNF CNF.Triangle in
theorem evaluate (xs : Bits) :
    Cube.Trial.evaluate xs = test (fun i => xs[i-1]?.getD false) formula := by
  simp only [Cube.Trial.evaluate, lookup]

open CNF in
theorem index (f : Formula) (n : Nat) : Resolution.atIndex f (n+1) = f[n]? :=
  lookup f n

end NyeStack.Continuity

#print axioms NyeStack.Continuity.lookup
#print axioms NyeStack.Continuity.chosen
#print axioms NyeStack.Continuity.exactSelection
#print axioms NyeStack.Continuity.step
#print axioms NyeStack.Continuity.walks
#print axioms NyeStack.Continuity.costs
#print axioms NyeStack.Continuity.rounding
#print axioms NyeStack.Continuity.literals
#print axioms NyeStack.Continuity.equalFin
#print axioms NyeStack.Continuity.moves
#print axioms NyeStack.Continuity.goal
#print axioms NyeStack.Continuity.choose
#print axioms NyeStack.Continuity.menu
#print axioms NyeStack.Continuity.evaluate
#print axioms NyeStack.Continuity.index
"""
EXPECTED = """'NyeStack.Continuity.lookup' depends on axioms: [propext, Classical.choice]
'NyeStack.Continuity.chosen' depends on axioms: [propext, Classical.choice, Quot.sound]
'NyeStack.Continuity.exactSelection' depends on axioms: [propext, Classical.choice, Quot.sound]
'NyeStack.Continuity.step' depends on axioms: [propext, Classical.choice]
'NyeStack.Continuity.walks' depends on axioms: [propext, Classical.choice]
'NyeStack.Continuity.costs' depends on axioms: [propext, Classical.choice, Quot.sound]
'NyeStack.Continuity.rounding' depends on axioms: [propext, Classical.choice, Quot.sound]
'NyeStack.Continuity.literals' depends on axioms: [propext, Classical.choice, Quot.sound]
'NyeStack.Continuity.equalFin' depends on axioms: [propext, Classical.choice, Quot.sound]
'NyeStack.Continuity.moves' depends on axioms: [propext, Classical.choice, Quot.sound]
'NyeStack.Continuity.goal' depends on axioms: [propext, Classical.choice, Quot.sound]
'NyeStack.Continuity.choose' depends on axioms: [propext, Classical.choice, Quot.sound]
'NyeStack.Continuity.menu' depends on axioms: [propext, Classical.choice, Quot.sound]
'NyeStack.Continuity.evaluate' depends on axioms: [propext, Classical.choice, Quot.sound]
'NyeStack.Continuity.index' depends on axioms: [propext, Classical.choice]
"""
INVALID = """import Continuity
open NyeStack.Bounds
example : verdict (499:Rat) 500 500 = .accept := NyeStack.Continuity.rounding.1
"""


def verify(tools, root):
    observed = tools.build(root, "Continuity", PROGRAM.encode())
    if observed != EXPECTED:
        raise ValueError("Continuity.lean: NYE-A2-09 a compatibility proof changed its dependencies. "
                         "Inspect each axiom report and rerun check.py.")
    (root / "WrongEndpoint.lean").write_text(INVALID)
    message = tools.invoke(root, "WrongEndpoint.lean", rejected=True)
    if "WrongEndpoint.lean:3:" not in message or "accept" not in message or "refine" not in message:
        raise ValueError("WrongEndpoint.lean: NYE-A2-09 the wrong rounding endpoint was not refused as expected. "
                         "Restore the typed contradiction and rerun check.py.")
    return dict(source=sha256(PROGRAM.encode()).hexdigest(), proofs=len(observed.splitlines()),
                reports=observed.splitlines(), rejected=sha256(INVALID.encode()).hexdigest())
