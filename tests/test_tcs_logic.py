"""Check the four complexity examples and the finite normalization extension."""

from fractions import Fraction
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
NORMALIZATION = "develop-mathematical-theory"


def script(skill):
    return "scripts/normalization.py" if skill == NORMALIZATION else "scripts/example.py"


def replay(skill):
    return json.loads(subprocess.check_output(
        [sys.executable, "-IB", script(skill)], cwd=SKILLS / skill, timeout=10))


def helpers(skill):
    return run_path(str(SKILLS / skill / script(skill)))


class ComplexityExamples(unittest.TestCase):
    def test_fixed_query_before_oracle(self):
        name = "audit-proof-barriers"
        result = replay(name)
        for key, rows in [("agreement", ["00", "11"]),
                          ("unrestricted", ["00", "01", "10", "11"])]:
            report = result[key]
            self.assertIs(report["uniform"], key == "agreement")
            self.assertIs(report["per_oracle"], True)
            attempts = report["strategies"]
            self.assertCountEqual([(s["query"], s["reply"]) for s in attempts],
                                  product((0, 1), ("00", "01", "10", "11")))
            for attempt in attempts:
                i, reply = attempt["query"], attempt["reply"]
                self.assertCountEqual(attempt["failures"],
                                      [r for r in rows if int(reply[int(r[i])]) != ("1" in r)])
        # On a shifted promise, only a query to the second position can work.
        shifted = helpers(name)["audit"](["00", "01"])
        self.assertEqual([s["query"] for s in shifted["strategies"] if not s["failures"]], [1])

    def test_gate_basis_controls_support_and_depth(self):
        name = "prove-circuit-lower-bounds"
        report = replay(name)
        self.assertEqual(report["inputs"], 5)
        self.assertEqual(len(report["layers"]), 4)
        for d, masks in enumerate(report["layers"]):
            self.assertCountEqual(masks, [m for m in range(32) if m.bit_count() <= 2 ** d])
        self.assertCountEqual([(r["fan_in"], r["depth"]) for r in report["circuits"]],
                              [(2, 3), (5, 1)])
        for row in report["circuits"]:
            self.assertEqual(row["table"], [m.bit_count() % 2 for m in range(32)])
        build = helpers(name)["parity_tree"]
        self.assertEqual(build((1,), 2), (1, 0))
        self.assertEqual(build((1, 1, 1, 0), 3), (1, 2))
        with self.assertRaisesRegex(ValueError, "fan-in"):
            build((0, 1), 1)

    def test_transcripts_cover_the_full_product(self):
        report = replay("prove-communication-bounds")
        diagonal = report["diagonal"]
        self.assertTrue(diagonal["monochromatic"])
        self.assertFalse(diagonal["valid"])
        row, col = diagonal["missing"]
        self.assertIn(row, range(4))
        self.assertIn(col, range(4))
        self.assertNotEqual(row, col)
        self.assertEqual([cell["valid"] for cell in report["singletons"]], [True] * 4)
        cells = []
        self.assertEqual(len(report["leaves"]), 8)
        for transcript, leaf in report["leaves"].items():
            self.assertTrue(leaf["valid"])
            self.assertEqual(len(transcript), 3)
            for x, y in leaf["cells"]:
                self.assertEqual(int(transcript[:2], 2), x)
                self.assertEqual(int(transcript[-1]), int(x == y))
                cells.append((x, y))
        self.assertCountEqual(cells, product(range(4), repeat=2))

    def test_every_nonempty_leaf_on_two_rows_and_three_columns(self):
        inspect = helpers("prove-communication-bounds")["inspect_leaf"]
        grid = list(product(range(2), range(3)))
        for mask in range(1, 1 << len(grid)):
            cells = {p for j, p in enumerate(grid) if (mask >> j) & 1}
            # Compare pairwise crossing closure with the reported rectangle.
            closed = all((x, v) in cells for (x, y), (u, v) in product(cells, repeat=2))
            one_color = all(x == y for x, y in cells) or all(x != y for x, y in cells)
            report = inspect(cells)
            self.assertIs(report["missing"] is None, closed)
            self.assertIs(report["monochromatic"], one_color)
            self.assertIs(report["valid"], closed and one_color)

    def test_restriction_uses_induced_probabilities(self):
        name = "verify-cryptographic-reductions"
        report = replay(name)
        self.assertEqual(report["constant"]["conditional"], "2/3")
        self.assertEqual(report["constant"]["uniform_labels"], "1/2")
        self.assertEqual(report["constant"]["reduced"], "1/2")
        self.assertEqual(report["rare_failure"]["failures"], [3])
        self.assertEqual(report["rare_failure"]["unrestricted"], "7/8")
        analyze = helpers(name)["analyze"]
        # Label 0 has three valid preimages. Negative indices and abstentions fail.
        for a, b in product((None, -1, 0, 1, 2, 3, 4, 5), repeat=2):
            row = analyze([0, 0, 0, 1, 2], {0: a, 2: b})
            wins = 3 * (a in (0, 1, 2)) + (b == 4)
            self.assertEqual(Fraction(row["conditional"]), Fraction(wins, 4))
            self.assertEqual(Fraction(row["call_probability"]), Fraction(4, 5))
            self.assertEqual(Fraction(row["reduced"]), Fraction(wins, 5))
        with self.assertRaisesRegex(ValueError, "positive probability"):
            analyze([1], {})

    def test_annotation_reduction_and_weak_premise(self):
        report = replay(NORMALIZATION)
        full, frozen = report["full"], report["frozen"]
        self.assertFalse(full["system_weak"])
        self.assertFalse(full["system_strong"])
        self.assertCountEqual(full["pointwise_failures"], ["T[A]", "T[B]"])
        self.assertEqual(full["strong"], ["v"])
        self.assertCountEqual(frozen["strong"], ["T[A]", "T[B]", "v"])
        self.assertEqual(frozen["pointwise_failures"], [])

    def test_all_three_vertex_rewrite_relations(self):
        classify = helpers(NORMALIZATION)["classify"]
        states = range(3)
        for mask in range(512):
            graph = {s: [t for t in states if mask & (1 << (3 * s + t))] for s in states}
            # Every shortest normalizing path is simple. Three steps force a repeat.
            weak, strong = set(), set()
            for s in states:
                frontier = {s}
                for _ in states:
                    if any(not graph[v] for v in frontier):
                        weak.add(s)
                    frontier = {t for v in frontier for t in graph[v]}
                if not frontier:
                    strong.add(s)
            report = classify(graph)
            self.assertEqual(report["weak"], sorted(weak))
            self.assertEqual(report["strong"], sorted(strong))
            self.assertEqual(report["pointwise_failures"], sorted(weak - strong))
            self.assertIs(report["system_weak"], len(weak) == 3)
            self.assertIs(report["system_strong"], len(strong) == 3)
        with self.assertRaisesRegex(ValueError, "missing"):
            classify({"A": ["B"]})


if __name__ == "__main__":
    unittest.main()
