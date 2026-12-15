"""Independently state the survey and moment contracts and try stronger claims."""

from pathlib import Path
from runpy import run_path


SKILLS = Path(__file__).resolve().parents[1] / "skills"
CONTRACT = run_path(str(Path(__file__).with_name("lean_contract.py")))
SURVEY = """
open Survey
example (a b : Nat) :
    (0 < b ∧ ∃ p q : Nat, 0 < q ∧ q ≤ 4*p ∧ 2*p ≤ q ∧ a*q = (4*p)*b) ↔
    0 < b ∧ b ≤ a ∧ a ≤ 2*b := identifiedSet a b
example : Compatible 3 3 ∧ Compatible 4 2 ∧ 3+3 = 4+2 ∧ 3 ≠ 4 := ambiguity
example : ¬ Compatible 4 1 := excluded
"""
KINETIC = """
open Kinetic
example : left = [-2,-2,-2,-2,-2,2,2,2,2,2] := rfl
example : right = [-1,-1,-1,-1,-1,-1,-1,-1,4,4] := rfl
example : measured left = (10,0,40) ∧ measured right = (10,0,40) := sameData
example : flux left = 0 ∧ flux right = 120 := differentFlux
def moments (v : List Int) := (v.length, v.sum, (v.map fun t => t*t).sum)
example : ¬ ∃ g : Nat × Int × Int → Int, ∀ v : List Int, moments v = (10,0,40) →
  g (moments v) = (v.map fun t => t*t*t).sum := obstruction
example (v : List Int) (h : ∀ t ∈ v, t = -2 ∨ t = 2) :
  (v.map fun t => t*t*t).sum = 4 * v.sum := restricted v h
"""


def main():
    lean = CONTRACT["pinned_lean"]()
    check = CONTRACT["check"]
    check(lean, SKILLS / "bound-inverse-problems/references/Survey.lean", SURVEY, [
        f"'Survey.{name}' does not depend on any axioms"
        for name in ("identifiedSet", "ambiguity", "excluded")
    ], [
        ("example : Compatible 4 1 := ambiguity.2.1", "Compatible 4 1"),
        ("example : ¬ Compatible 4 2 := excluded", "Compatible 4 2"),
    ])
    check(lean, SKILLS / "validate-kinetic-closures/references/Kinetic.lean", KINETIC, [
        "'Kinetic.sameData' does not depend on any axioms",
        "'Kinetic.differentFlux' does not depend on any axioms",
        "'Kinetic.obstruction' does not depend on any axioms",
        "'Kinetic.restricted' depends on axioms: [propext]",
    ], [
        ("example : flux right = 0 := differentFlux.right", "flux right = 0"),
        ("example (v : List Int) : flux v = 4 * v.sum := restricted v", "flux v = 4 * v.sum"),
    ])


if __name__ == "__main__":
    main()
