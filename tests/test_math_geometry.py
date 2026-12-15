"""Replay installed-style exercises and challenge the inferences with independent finite oracles."""

from fractions import Fraction
from itertools import combinations, permutations, product
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


def tool(name):
    return run_path(str(SKILLS / name / "scripts/example.py"))


def replay(name):
    return json.loads(subprocess.check_output(
        [sys.executable, "-IB", "scripts/example.py"], cwd=SKILLS / name, timeout=10))


class FibersAndHomology(unittest.TestCase):
    def test_base_and_extension(self):
        rows = replay("analyze-geometric-fibers")
        self.assertCountEqual([(row["p"], row["t"]) for row in rows],
                              [(p, t) for p in (2, 5) for t in range(p)])
        for row in rows:
            p, t = row["p"], row["t"]
            # A quadratic extension contains all roots. Use u²=2 over F5 and u²=u+1 over F2.
            c, d = (2, 0) if p == 5 else (1, 1)
            roots = [(a, b) for a, b in product(range(p), repeat=2)
                     if (a*a+c*b*b) % p == t and (2*a*b+d*b*b) % p == 0]
            self.assertEqual(row["geometric_distinct"], len(roots))
            self.assertEqual(row["rational"], [a for a, b in roots if b == 0])
            self.assertEqual(row["repeated"], row["rational"] if len(roots) == 1 else [])

    def test_fiber_requires_a_supported_field_and_representative(self):
        fiber = tool("analyze-geometric-fibers")["fiber"]
        for args in [(5, 5), (2, -1), (5, True), (4, 2), (5.0, 1)]:
            with self.assertRaisesRegex(ValueError, "representative"):
                fiber(*args)

    def test_filtration_does_not_determine_extension(self):
        rows = replay("trace-homological-arguments")
        self.assertEqual(set(rows), {"diagonal", "twisted"})
        for name, order in [("diagonal", 2), ("twisted", 4)]:
            self.assertEqual(rows[name]["subgroup"], [[0, 0], [1, 0]])
            self.assertEqual(rows[name]["lifts"], [[0, 1], [1, 1]])
            self.assertEqual(rows[name]["lift_orders"], [order, order])
            self.assertIs(rows[name]["splits"], order == 2)

    def test_twist_parity(self):
        # The gcd of the matrix entries is the first Smith factor, the index is four.
        # Even twists give two factors of two, odd twists give a cyclic group.
        quotient = tool("trace-homological-arguments")["quotient"]
        for a in range(-8, 9):
            value = quotient(a)
            self.assertIs(value["splits"], a % 2 == 0)
            self.assertEqual(value["lift_orders"], [4 if a % 2 else 2] * 2)


class RealizationsAndTopology(unittest.TestCase):
    def test_both_sides_of_contact(self):
        rows = replay("certify-geometric-realizations")
        self.assertIs(rows["touch"]["feasible"], True)
        self.assertCountEqual(rows["touch"]["contacts"], [[0, 1], [0, 2], [1, 3], [2, 3]])
        self.assertEqual(rows["touch"]["least_squared_gap"], "0")
        self.assertIs(rows["inward"]["feasible"], False)
        self.assertEqual(rows["inward"]["outside"], [])
        self.assertEqual(rows["inward"]["overlaps"], [[2, 3]])
        self.assertEqual(Fraction(rows["inward"]["least_squared_gap"]),
                         Fraction(1 - 4 * 10**12, 10**24))
        self.assertIs(rows["outward"]["feasible"], False)
        self.assertEqual(rows["outward"]["outside"], [3])
        self.assertEqual(rows["outward"]["overlaps"], [])

    def test_relabeling_and_coincidence(self):
        packing = tool("certify-geometric-realizations")["packing"]
        for points in permutations([(1, 1), (3, 1), (1, 3), (3, 3)]):
            actual = packing(points)
            self.assertTrue(actual["feasible"])
            self.assertCountEqual(actual["contacts"], [(i, j) for i, j in combinations(range(4), 2)
                                                       if any(a == b for a, b in zip(points[i], points[j]))])
            self.assertFalse(packing(points[:3] + (points[0],))["feasible"])
        with self.assertRaisesRegex(ValueError, "four"):
            packing([(1, 1)])
        with self.assertRaisesRegex(ValueError, "Fraction"):
            packing([(1, 1.0)] * 4)

    def test_subdivision_and_branch_points(self):
        rows = replay("verify-topological-invariants")
        self.assertEqual(rows["bow"], {"euler": -1, "exceptional_valences": [4]})
        self.assertEqual(rows["bow"], rows["subdivided"])
        self.assertEqual(rows["theta"], {"euler": -1, "exceptional_valences": [3, 3]})

    def test_every_edge_can_be_subdivided(self):
        invariants = tool("verify-topological-invariants")["invariants"]
        # A star has four ends and one branch point. A circle has neither.
        for edges, euler, valences in [([(0, i) for i in range(1, 5)], 1, [1, 1, 1, 1, 4]),
                                        ([(i, (i+1) % 5) for i in range(5)], 0, [])]:
            for u, v in edges:
                new = [edge for edge in edges if edge != (u, v)] + [(u, 5), (5, v)]
                self.assertEqual(invariants(new), dict(euler=euler, exceptional_valences=valences))


class AnalysisAndRegularity(unittest.TestCase):
    def test_exhaustion_dependence(self):
        rows = replay("justify-analytic-transforms")
        for key, denominator in (("damped", 2), ("undamped", 1)):
            self.assertEqual([r["n"] for r in rows[key]], [1, 2, 4, 8])
            for row in rows[key]:
                self.assertEqual(Fraction(row["wider"]), 0)
                self.assertEqual(Fraction(row["square"]), Fraction(1, denominator**(row["n"]-1)))

    def test_arbitrary_rectangles(self):
        rectangle = tool("justify-analytic-transforms")["rectangle"]
        for r, c in product(range(1, 8), repeat=2):
            for q in (Fraction(-2, 3), Fraction(0), Fraction(1)):
                # Only column c can cut a nonzero row between its opposing terms.
                self.assertEqual(rectangle(r, c, q), q**(c-1) if r >= c else 0)

    def test_concentration(self):
        rows = replay("prove-regularity-estimates")
        for case, power in [("critical", 1), ("smaller", 2)]:
            self.assertEqual([r["m"] for r in rows[case]], [2, 4, 8])
            for row in rows[case]:
                m = row["m"]
                self.assertEqual(Fraction(row["height"]), Fraction(1, m**power))
                self.assertEqual(Fraction(row["mass"]), Fraction(2, 3*m**(2*power+2)))
                self.assertEqual(Fraction(row["energy"]), Fraction(2, m**(2*power-2)))

    def test_affine_integrals_ignore_partition(self):
        integrals = tool("prove-regularity-estimates")["integrals"]
        # u(x) = 3x - 1 on [0,1] has integral of u² equal to 1 and constant slope 3.
        for n in range(1, 9):
            nodes = [(Fraction(i, n), Fraction(3*i, n) - 1) for i in range(n+1)]
            self.assertEqual(integrals(nodes), (1, 9))
        with self.assertRaisesRegex(ValueError, "increase"):
            integrals([(0, 0), (0, 1)])


class RecurrenceAndProbability(unittest.TestCase):
    def test_exceptional_cycle(self):
        eight, twelve = replay("analyze-orbits-and-recurrence")
        self.assertEqual(eight, dict(modulus=8, returning=[0], hit_zero=list(range(8)), witness=None))
        self.assertEqual(twelve, dict(modulus=12, returning=[0, 4, 8], hit_zero=[0, 3, 6, 9],
                                      witness=dict(start=1, transient=[1, 2], cycle=[4, 8])))

    def test_periods_and_basins(self):
        module = tool("analyze-orbits-and-recurrence")
        for n in range(1, 40):
            odd = n
            while odd % 2 == 0:
                odd //= 2
            # To hit zero x needs the odd part. To return x needs the full two-part.
            row = module["classify"](n)
            self.assertEqual(row["hit_zero"], list(range(0, n, odd)))
            self.assertEqual(row["returning"], list(range(0, n, n//odd)))
            for x in range(n):
                path = module["orbit"](n, x)
                states = path["transient"] + path["cycle"]
                self.assertEqual(len(states), len(set(states)))
                self.assertEqual(states + path["cycle"][:1],
                                 [x * pow(2, k, n) % n for k in range(len(states)+1)])

    def test_pairwise_independence_and_sharp_bound(self):
        rows = replay("prove-probabilistic-bounds")
        self.assertEqual(set(rows), {"independent", "even", "odd"})
        for name, probability in [("independent", "1/8"), ("even", "1/4"), ("odd", "0")]:
            self.assertEqual(rows[name]["pairs"], {ij: ["1/4"] * 4 for ij in ("01", "02", "12")})
            self.assertEqual(rows[name]["all_zero"], probability)

    def test_couplings_preserve_marginals(self):
        law = tool("prove-probabilistic-bounds")["law"]
        for k in range(5):
            even = [(0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0)]
            odd = [(1, 1, 1), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
            data = law(even*k + odd*(4-k))
            self.assertEqual(Fraction(data["all_zero"]), Fraction(k, 16))
            for pair in data["pairs"].values():
                self.assertEqual(pair, ["1/4"] * 4)
        # A skew law exposes a repeated pair index or wrong bit order hidden by symmetry.
        skew = law([(0, 0, 1), (1, 0, 1)])
        self.assertEqual(skew["pairs"], {"01": ["1/2", "0", "1/2", "0"],
                                         "02": ["0", "1/2", "0", "1/2"],
                                         "12": ["0", "1", "0", "0"]})


if __name__ == "__main__":
    unittest.main()
