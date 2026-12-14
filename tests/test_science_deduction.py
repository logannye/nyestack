"""Challenge both deduction checkers from an unrelated directory through the installed CLI."""

from fractions import Fraction
import itertools
import json
from math import comb
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
LOGIC = "formalize-mathematics"
ALGEBRA = "perform-symbolic-computation"


def example(skill, part):
    return json.loads((SKILLS / skill / "examples" / (part + ".json")).read_bytes())


class DeductionTests(unittest.TestCase):
    def replay(self, skill, problem, evidence, expected="verified"):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for filename, item in (("goal", problem), ("term", evidence)):
                (root / filename).write_text(json.dumps(item), encoding="utf-8")
            run = subprocess.run([sys.executable, "-IB", RUNNER, skill, "goal", "term"],
                                 cwd=root, capture_output=True, text=True, timeout=10)
        if expected == "invalid":
            self.assertEqual(run.returncode, 2, run)
            self.assertEqual(run.stdout, "", run)
            self.assertNotIn("Traceback", run.stderr)
            return run.stderr
        self.assertEqual(run.returncode, int(expected != "verified"), run)
        result = json.loads(run.stdout)
        self.assertEqual(result["status"], expected, result)
        return result

    def test_original_assumptions_and_claim_survive(self):
        p, e = example(LOGIC, "problem"), example(LOGIC, "evidence")
        self.replay(LOGIC, p, e)
        self.replay(LOGIC, dict(p, goal=["imp", "Q", "P"]), e, "unresolved")
        self.replay(LOGIC, dict(p, premises=[["imp", "Q", "P"], ["imp", "Q", "R"]]), e, "unresolved")
        self.replay(LOGIC, p, dict(e, goal="Q"), "invalid")
        self.replay(LOGIC, {"premises": ["P"], "goal": "P"}, {"proof": ["hyp", False]}, "invalid")

    def test_scoped_hypotheses_and_weakening(self):
        local = ["intro", "P", ["hyp", 0]]
        p = {"premises": [], "goal": ["and", ["imp", "P", "P"], "P"]}
        result = self.replay(LOGIC, p, {"proof": ["pair", local, ["hyp", 0]]}, "unresolved")
        self.assertIn("outside", result["details"]["reason"])
        self.replay(LOGIC, dict(p, premises=["P"]), {"proof": ["pair", local, ["hyp", 0]]})
        self.replay(LOGIC, dict(p, premises=["P"]),
                    {"proof": ["pair", ["intro", "P", ["hyp", 1]], ["hyp", 0]]})

    def test_eliminate_both_disjuncts_and_reject_a_single_successful_branch(self):
        hyp = ["hyp", 0]
        p = {"premises": [["or", "P", "Q"]], "goal": ["or", "Q", "P"]}
        self.replay(LOGIC, p, {"proof": ["cases", hyp, ["inr", "Q", ["hyp", 1]],
                                         ["inl", ["hyp", 1], "P"]]})
        self.replay(LOGIC, dict(p, goal="P"), {"proof": ["cases", hyp, ["hyp", 1], ["hyp", 1]]},
                    "unresolved")

    def test_false_elimination_requires_a_contradiction(self):
        hyp = ["hyp", 0]
        p = {"premises": [["and", "P", ["imp", "P", ["bottom"]]]], "goal": "Q"}
        contradiction = ["apply", ["right", hyp], ["left", hyp]]
        self.replay(LOGIC, p, {"proof": ["absurd", contradiction, "Q"]})
        self.replay(LOGIC, p, {"proof": ["absurd", ["left", hyp], "Q"]}, "unresolved")

    def test_all_logic_valuations(self):
        # The converse to P → Q fails exactly when Q is true and P is false.
        p = {"premises": [["imp", "P", "Q"]], "goal": ["imp", "Q", "P"]}
        for x, y in itertools.product((True, False), repeat=2):
            status = "refuted" if y and not x else "unresolved"
            self.replay(LOGIC, p, {"counterexample": {"P": x, "Q": y}}, status)
        for bad in ({"P": 0, "Q": 1}, {"Q": True}, {"P": False, "Q": True, "R": True}):
            self.replay(LOGIC, p, {"counterexample": bad}, "invalid")
        p = {"premises": [["and", "P", "Q"]], "goal": ["or", "R", ["bottom"]]}
        self.replay(LOGIC, p, {"counterexample": {"P": True, "Q": True, "R": False}}, "refuted")

    def test_ideal_certificate_and_separating_point(self):
        p, e = example(ALGEBRA, "problem"), example(ALGEBRA, "evidence")
        self.replay(ALGEBRA, p, e)
        self.replay(ALGEBRA, p, {"multipliers": [["+", "y", "x"]]})
        self.replay(ALGEBRA, p, {"multipliers": [0]}, "unresolved")
        self.replay(ALGEBRA, p, {"multipliers": []}, "invalid")
        point = {"counterexample": {"x": 2, "y": "1/2"}}
        self.replay(ALGEBRA, p, point, "unresolved")
        changed = dict(p, generators=[["-", ["*", "x", "y"], 1]])
        self.replay(ALGEBRA, changed, e, "unresolved")
        result = self.replay(ALGEBRA, changed, point, "refuted")
        self.assertEqual(Fraction(result["details"]["difference"]), 4 - Fraction(1, 4))
        self.replay(ALGEBRA, p, {"counterexample": {"x": 2, "y": 2}}, "unresolved")

    def test_multiple_generators_with_exact_variable_order(self):
        p = {"variables": ["z", "x", "y"], "left": ["-", ["*", "x", "z"], 1], "right": 0,
             "generators": [["-", "x", "y"], ["-", ["*", "y", "z"], 1]]}
        self.replay(ALGEBRA, p, {"multipliers": ["z", 1]})
        self.replay(ALGEBRA, p, {"multipliers": [1, "z"]}, "unresolved")
        result = self.replay(ALGEBRA, dict(p, generators=[], right=-1), {"multipliers": []}, "refuted")
        self.assertEqual(result["details"]["powers"], [1, 1, 0])

    def test_membership_is_stronger_than_vanishing(self):
        p = {"variables": ["x"], "left": "x", "right": 0, "generators": [["^", "x", 2]]}
        self.replay(ALGEBRA, p, {"multipliers": [0]}, "unresolved")
        self.replay(ALGEBRA, p, {"counterexample": {"x": 0}}, "unresolved")
        self.replay(ALGEBRA, p, {"counterexample": {"x": 1}}, "unresolved")

    def test_unknown_logic_and_depth_are_unsupported(self):
        p = {"premises": [], "goal": "X"}
        self.replay(LOGIC, p, {"proof": ["admit", "X"]}, "invalid")
        self.replay(LOGIC, dict(p, goal=["iff", "X", "Y"]), {"proof": ["hyp", 0]}, "invalid")
        term = ["hyp", 0]
        for _ in range(41):
            term = ["intro", "X", term]
        self.replay(LOGIC, p, {"proof": term}, "invalid")

    def test_missing_constant_and_empty_products(self):
        e = {"multipliers": []}
        p = {"variables": ["x"], "left": ["^", 0, 0], "right": 1, "generators": []}
        self.replay(ALGEBRA, p, e)
        result = self.replay(ALGEBRA, dict(p, right="1/3"), e, "refuted")
        self.assertEqual(result["details"]["powers"], [0])
        self.assertEqual(result["details"]["coefficient"], "2/3")

    def test_binomial_family_against_integer_combinatorics(self):
        for n in range(1, 7):
            right = 0
            for k in range(n + 1):
                term = ["*", str(Fraction(comb(n, k), 2 ** k)), ["*", ["^", "x", n - k], ["^", "y", k]]]
                right = ["+", right, term]
            p = {"variables": ["x", "y"], "generators": [],
                 "left": ["^", ["+", "x", ["*", "1/2", "y"]], n], "right": right}
            self.replay(ALGEBRA, p, {"multipliers": []})

    def test_no_implicit_field_operations_or_partial_expansions(self):
        p = {"variables": ["x", "y"], "generators": [], "right": 1}
        for left in (["/", "x", "x"], ["^", "x", -1], ["^", "x", True], ["^", "x", 33],
                     ["^", 10 ** 30, 32], ["^", ["^", "x", 16], 17], "z", "1/0", True):
            self.replay(ALGEBRA, dict(p, left=left), {"multipliers": []}, "invalid")
        self.replay(ALGEBRA, dict(p, left=1, variables=["x", "x"]), {"multipliers": []}, "invalid")
