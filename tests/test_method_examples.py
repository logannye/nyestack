"""Independent arithmetic and adverse controls for the three public transfer examples."""

from fractions import Fraction
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


def script(name):
    return SKILLS / name / "scripts/example.py"


def replay(name):
    return json.loads(subprocess.check_output([sys.executable, "-IB", script(name)], timeout=10))


class MethodExamples(unittest.TestCase):
    def test_orientation_is_necessary(self):
        result = replay("design-representations")
        self.assertEqual(result["total"], 9 * 8 * 7)
        # Three rows, three columns and two diagonals each allow six straight permutations.
        self.assertEqual(result["straight"], 8 * 6)
        self.assertEqual(result["distance_errors"], (result["total"] - result["straight"]) // 2)
        self.assertEqual(result["with_orientation_errors"], 0)
        geometry = run_path(str(script("design-representations")))
        left, right = result["collision"]
        rotated = [(2 - y, x) for x, y in left]
        for points, label in ((left, 1), (right, -1), (rotated, 1)):
            self.assertEqual(geometry["distances"](*points), (1, 1, 2))
            self.assertEqual(geometry["signed_turn"](*points), label)

    def test_error_shift_and_unknown_site(self):
        report = replay("stress-test-generalization")
        self.assertEqual(Fraction(report["observed_excess"]), Fraction(13 - 19, 100))
        # Construct a population with 100 cases and count mistakes on each side directly.
        for b_count in range(0, 101, 5):
            old = Fraction(100 - b_count, 5) + Fraction(b_count, 10)
            new = Fraction(100 - b_count, 10) + Fraction(4 * b_count, 10)
            self.assertEqual(new <= old, Fraction(b_count, 100) <= Fraction(report["tie_at_B"]))
            if b_count == 50:
                self.assertEqual(new - old, 100 * Fraction(report["balanced_excess"]))
        self.assertEqual([Fraction(s) for s in report["with_unseen_site"]],
                         [Fraction(9 * (13 - 19) + x, 1000) for x in (-100, 100)])

    def test_mass_is_insufficient(self):
        reports = replay("validate-scientific-ml")
        self.assertEqual([(r["cells"], r["steps"]) for r in reports], [(4, 1), (8, 1), (8, 4)])
        for row in reports:
            r = Fraction(row["cells"]**2, 64 * row["steps"])
            mode = (1 - 4 * r) ** row["steps"]
            self.assertTrue(row["conserved"])
            self.assertEqual(Fraction(row["mass"]), 1)
            self.assertEqual(Fraction(row["ratio"]), r)
            self.assertEqual(Fraction(row["amplitude"]), mode)
            self.assertEqual(Fraction(row["minimum"]), 1 - abs(mode))
            self.assertEqual(Fraction(row["maximum"]), 1 + abs(mode))
        advance = run_path(str(script("validate-scientific-ml")))["advance"]
        self.assertEqual(advance([3] * 8, 1), [3] * 8)
        self.assertEqual(advance([4, 0, 0, 0], Fraction(1, 4)), [2, 1, 0, 1])
