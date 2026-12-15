"""Independent controls for the seven discrete mathematics and logic exercises."""

from fractions import Fraction
from itertools import permutations, product
import json
from math import gcd
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


def replay(name):
    """Exercise the reader's command with no project modules on the import path."""
    return json.loads(subprocess.check_output(
        [sys.executable, "-IB", "scripts/example.py"], cwd=SKILLS / name, timeout=10))


def module(name):
    return run_path(str(SKILLS / name / "scripts/example.py"))


def graceful_count(n):
    """Build paths from signed edge differences. Translation fixes the minimum label at zero."""
    count = 0
    for steps in permutations(range(1, n)):
        for signs in product((-1, 1), repeat=n - 1):
            labels = [0]
            for step, sign in zip(steps, signs):
                labels.append(labels[-1] + sign * step)
            if len(set(labels)) == n and max(labels) - min(labels) == n - 1:
                count += 1
    return count


class DiscreteExamples(unittest.TestCase):
    def test_rotation_orbits_reconstruct_each_labeled_word_once(self):
        name = "justify-symmetry-reductions"
        rings = module(name)["rings"]
        for n in (1, 3, 4, 6):
            result = replay(name) if n == 4 else rings(n)
            # A word fixed by rotation k is constant on each of gcd(k,n) cycles.
            fixed_sum = sum(2 ** gcd(k, n) for k in range(n))
            self.assertEqual(len(result["orbits"]) * n, fixed_sum)
            self.assertEqual(result["labeled"], 2 ** n)
            self.assertTrue(result["constant_ones"])
            labeled = []
            marked = []
            for row in result["orbits"]:
                rep = row["representative"]
                shifts = row["shifts"]
                self.assertEqual(rep, min(shifts))
                self.assertEqual(row["weight"], len(shifts))
                self.assertEqual(row["stabilizer"],
                                 [i for i in range(n) if (rep + rep)[i:i + n] == rep])
                for word, k in shifts.items():
                    self.assertIn(k, range(n))
                    self.assertEqual("".join(rep[(i + k) % n] for i in range(n)), word)
                    labeled.append(word)
                if 0 < rep.count("1") < n:
                    marked.append(rep)
            self.assertCountEqual(result["split_by_mark"], marked)
            self.assertCountEqual(labeled, [format(i, f"0{n}b") for i in range(2 ** n)])

    def test_integer_and_fractional_cycle_bounds(self):
        rows = replay("prove-extremal-bounds")
        self.assertEqual([r["n"] for r in rows], list(range(3, 9)))
        for r in rows:
            n = r["n"]
            # An injection from selected vertices to their unselected clockwise neighbors.
            chosen = set(r["construction"])
            self.assertEqual(len(chosen), len(r["construction"]))
            self.assertTrue(chosen <= set(range(n)))
            self.assertTrue(chosen.isdisjoint({(x + 1) % n for x in chosen}))
            self.assertTrue(r["legal"])
            self.assertEqual(len(chosen), n // 2)
            self.assertEqual(r["upper"], len(chosen))
            self.assertEqual(r["optimum"], len(chosen))
            self.assertEqual(Fraction(r["fractional"]), Fraction(n, 2))
            self.assertIs(r["all_even_legal"], n % 2 == 0)

    def test_failed_lift_and_relabeling(self):
        result = replay("analyze-minimal-counterexamples")
        rows = result["paths"]
        self.assertEqual([r["vertices"] for r in rows], list(range(2, 7)))
        for row in rows:
            self.assertEqual(row["graceful"], graceful_count(row["vertices"]))
            # Starting from an endpoint with label zero forces alternating maximum
            # and minimum unused labels to realize the remaining largest differences.
            self.assertEqual(row["extendable"], 1)
            self.assertEqual(row["violations"], [])
        old, fixed, repaired = result["witnesses"]
        self.assertEqual(old["labels"], [0, 2, 1])
        self.assertEqual(fixed["labels"], old["labels"] + [3])
        self.assertTrue(old["graceful"])
        self.assertFalse(fixed["graceful"])
        self.assertTrue(repaired["graceful"])
        a, b, c, d = repaired["labels"]
        self.assertEqual({a, b, c, d}, set(range(4)))
        self.assertEqual({abs(a - b), abs(b - c), abs(c - d)}, {1, 2, 3})

    def test_strategy_cannot_omit_an_opponent_or_invent_a_move(self):
        assess = run_path(str(SKILLS / "certify-game-strategies/scripts/example.py"))["assess"]
        for observations, moves in [((), ()), ((0,), (0,)), ((0, 1), (0, 2)), ((0, 1), (0, True))]:
            with self.assertRaisesRegex(ValueError, "binary entry"):
                assess(observations, moves)

    def test_one_strategy_must_agree_across_hidden_histories(self):
        result = replay("certify-game-strategies")
        for scope, winning in (("hidden", []), ("visible", [[0, 1]])):
            policies = result[scope]
            self.assertCountEqual([tuple(p["responses"]) for p in policies], product(range(2), repeat=2))
            self.assertEqual([p["responses"] for p in policies if p["forced"]], winning)
            for row in policies:
                left, right = row["responses"]
                self.assertEqual(row["conflicts"], [0] if scope == "hidden" and left != right else [])
                self.assertEqual(row["losses"], ([0] if left else []) + ([] if right else [1]))

    def test_parameters_change_the_automorphism_obstruction(self):
        name = "analyze-definability"
        plain, named = replay(name)
        identity, reversal = [0, 1, 2], [2, 1, 0]
        self.assertIsNone(plain["parameter"])
        self.assertCountEqual(plain["automorphisms"], [identity, reversal])
        self.assertEqual(plain["moves_zero"], [reversal])
        self.assertEqual(plain["formula"], [0, 2])
        self.assertEqual(named["parameter"], 2)
        self.assertEqual(named["automorphisms"], [identity])
        self.assertEqual(named["moves_zero"], [])
        self.assertEqual(named["formula"], [0])
        # Naming the central vertex leaves both endpoints interchangeable.
        central = module(name)["example"](1)
        self.assertCountEqual(central["moves_zero"], [tuple(reversal)])
        self.assertEqual(central["formula"], plain["formula"])

    def test_preserving_consistency_and_preserving_truth_values(self):
        result = replay("verify-relative-consistency")
        base = [[True, True], [True, False], [False, True]]
        self.assertCountEqual(result["base"], base)
        self.assertCountEqual(result["target"], base[1:])
        self.assertCountEqual([row["source"] for row in result["forward"]], base)
        for row in result["forward"]:
            self.assertIn(row["image"], base[1:])
            self.assertEqual(row["source"][0], row["image"][0])
            self.assertTrue(row["valid"])
        self.assertEqual(result["identity_failures"], [[True, True]])
        self.assertEqual(result["reverse_failures"], [])

    def test_empty_word_is_the_only_spurious_case(self):
        name = "prove-decidability-reductions"
        result = replay(name)
        self.assertEqual(result["machines"], 16 * 4)
        # All 16 tables accept with both states final. With just 1 final, a move
        # to 1 from 0 is necessary and sufficient. With just 0 final only the
        # table sending every move to 1 fails to return.
        self.assertEqual(result["positives"], 16 + 3 * 4 + 15)
        self.assertEqual(result["fresh_errors"], [])
        self.assertEqual(result["original_errors"],
                         [dict(table=[[1, 1], [1, 1]], accepting=[0], expected=False)])
        tools = module(name)
        # A deterministic cycle returns to zero only after the full length bound.
        for n in (1, 3, 5):
            table = [((i + 1) % n,) * 2 for i in range(n)]
            for accepting, expected in (([0], True), ([], False)):
                self.assertIs(tools["reachable"](table, accepting, True), expected)
                self.assertIs(tools["by_words"](table, accepting), expected)


if __name__ == "__main__":
    unittest.main()
