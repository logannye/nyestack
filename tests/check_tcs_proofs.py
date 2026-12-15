"""Check the reset and scan contracts in Lean, including nearby false bounds."""

from pathlib import Path
from runpy import run_path


SKILLS = Path(__file__).resolve().parents[1] / "skills"
CONTRACT = run_path(str(Path(__file__).with_name("lean_contract.py")))

# Restate both quantifier orders without using the definitions under test.
RESETS = """
open Synchronization Synchronization.Three State Letter

def pairSpec {Q A : Type} (f : Q → A → Q) (d : Nat) : Prop :=
  ∀ p q : Q, ∃ w : List A, w.length ≤ d ∧ w.foldl f p = w.foldl f q

def resetSpec {Q A : Type} (f : Q → A → Q) (d : Nat) : Prop :=
  ∃ w : List A, w.length ≤ d ∧ ∀ p q : Q, w.foldl f p = w.foldl f q

example {Q A : Type} (f : Q → A → Q) (d : Nat) (pairs : pairSpec f d)
    (q : Q) (rest : List Q) (all : ∀ p, p = q ∨ p ∈ rest) :
    resetSpec f (rest.length * d) := composePairs f pairs q rest all

example {Q A : Type} (f : Q → A → Q) (b : Nat) (cost : List A → Nat)
    (start : cost [] ≤ b)
    (drop : ∀ u : List A, ¬ (∀ p q, u.foldl f p = u.foldl f q) →
      ∃ v : List A, 0 < v.length ∧ v.length + cost (u ++ v) ≤ cost u) :
    resetSpec f b := fromPotential f b cost start drop

example : [s0,s1,s2].map (fun q => move q a) = [s1,s2,s0] := rfl
example : [s0,s1,s2].map (fun q => move q b) = [s0,s1,s0] := rfl
example : pairSpec move 3 ∧ ¬ resetSpec move 3 ∧ resetSpec move 4 := exampleResult
example : ¬ pairSpec move 2 := threeStates.2.2
"""
SCAN = """
open Sumset
example : [r0.advances,r1.advances,r2.advances,r3.advances] = [3,7,10,13] := trace.1
example : [0,r0.ip,r1.ip,r2.ip] = [0,0,1,2] := trace.2.1
example : [r0.cp,r1.cp,r2.cp,r3.cp] = [3,7,11,15] := trace.2.2
example : r3.values = List.range 16 ∧
    r0.advances + r1.advances + r2.advances + r3.advances = 33 ∧
    r0.advances + r1.advances + r2.advances + r3.advances > 32 := result
"""


def main():
    lean = CONTRACT["pinned_lean"]()
    check = CONTRACT["check"]
    check(lean, SKILLS / "analyze-automata-and-words/references/ResetRoutes.lean", RESETS, [
        "'Synchronization.composePairs' depends on axioms: [propext, Quot.sound]",
        "'Synchronization.Three.exampleResult' depends on axioms: [propext]",
        "'Synchronization.Three.threeStates' depends on axioms: [propext]",
        "'Synchronization.fromPotential' depends on axioms: [propext, Classical.choice, Quot.sound]",
    ], [
        ("example : resetSpec move 3 := exampleResult.1", "resetSpec move 3"),
        ("example : pairSpec move 2 := exampleResult.1", "pairSpec move 2"),
    ])
    check(lean, SKILLS / "derive-amortized-bounds/references/Sumset.lean", SCAN, [
        "'Sumset.trace' does not depend on any axioms",
        "'Sumset.result' does not depend on any axioms",
    ], [("example : successful = 32 := result.2.1", "successful = 32")])


if __name__ == "__main__":
    main()
