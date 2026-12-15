"""Rehearse the six computational examples and verify them with independent oracles."""

from fractions import Fraction
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
MODELS = "verify-model-simulations"
ALGEBRA = "verify-algebraic-algorithms"
HITTING = "construct-derandomizations"
CHAINS = "prove-complexity-bounds"
EFFECTIVE = "prove-arithmetic-reductions"


def functions(skill, script="example"):
    return run_path(str(SKILLS / skill / "scripts" / f"{script}.py"))


def replay(skill, script="example"):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / skill
        shutil.copytree(SKILLS / skill, root)
        path = f"scripts/{script}.py"
        guide = root / ("SKILL.md" if script == "example" else
                        f"references/{script.replace('_', '-')}.md")
        if f"python3 -IB {path}" not in guide.read_text(encoding="utf-8"):
            raise AssertionError(f"{guide}: check documented command for {path}")
        output = subprocess.check_output([sys.executable, "-IB", path], cwd=root, timeout=10)
        return json.loads(output)


class ModelSimulation(unittest.TestCase):
    def test_binary_widths_and_congruence(self):
        report = replay(MODELS)
        self.assertEqual(report["modulus"], 251)
        self.assertEqual(report["trace"][-1], dict(step=8, exact_bits=257, residue=64,
                                                  product_bits=16))
        simulate = functions(MODELS)["simulate"]
        for m in range(2, 49):
            trace = simulate(m, 10)
            self.assertEqual(len(trace), 11)
            integer = 2
            for i, row in enumerate(trace):
                self.assertEqual(row["step"], i)
                self.assertEqual(row["exact_bits"], integer.bit_length())
                self.assertEqual(row["residue"], integer % m)
                self.assertLessEqual(row["product_bits"], 2 * m.bit_length())
                integer *= integer
        self.assertEqual(simulate(2, 0)[0]["residue"], 0)
        with self.assertRaises(ValueError):
            simulate(1, 4)

    def test_oracle_cost_and_readout(self):
        report = replay(MODELS, "quantum_computation")
        for pair in ("00", "01", "10", "11"):
            expected = ["1", "0"] if pair[0] == pair[1] else ["0", "1"]
            self.assertEqual(report["exact"][pair], expected)
        self.assertEqual(report["relative"], dict(queries=3, failure="5/32", work=None))
        self.assertEqual(report["priced"], dict(queries=3, failure="5/32", work=71))
        majority = functions(MODELS, "quantum_computation")["majority"]
        costs = dict(preparation=2, readout=4, oracle=8, aggregation=5)
        for n in (1, 3, 5):
            # Each fresh run has three equiprobable outcomes, one of which is a failure.
            failures = sum(tape.count(0) > n // 2 for tape in product(range(3), repeat=n))
            result = majority(n, Fraction(1, 3), **costs)
            self.assertEqual(Fraction(result["failure"]), Fraction(failures, 3**n))
            self.assertEqual(result["work"], n*15 + 5)
        for key in costs:
            incomplete = {**costs, key: None}
            self.assertIsNone(majority(3, Fraction(0), **incomplete)["work"])
        with self.assertRaisesRegex(ValueError, "odd"):
            majority(2, Fraction(1, 4), **costs)


class AlgebraicAlgorithms(unittest.TestCase):
    def test_recursive_convolution(self):
        report = replay(ALGEBRA)
        self.assertEqual(report["full"], dict(coefficients=[4, 13, 28, 27, 18], products=9,
                                              padded=4))
        convolve = functions(ALGEBRA)["convolution"]
        for p, q in product(range(1, 10), repeat=2):
            left, right = list(range(-2, p-2)), list(range(2, q+2))
            expected = [0] * (p + q - 1)
            for i, u in enumerate(left):
                for j, v in enumerate(right):
                    expected[i+j] += u*v
            result = convolve(left, right)
            self.assertEqual(result["coefficients"], expected, (p, q))
            self.assertIn((result["padded"], result["products"]),
                          [(1, 1), (2, 3), (4, 9), (8, 27), (16, 81)])
            self.assertLess(result["padded"], 2*max(p, q))
            self.assertGreaterEqual(result["padded"], max(p, q))

    def test_singular_specialization_and_interpolation(self):
        diff = functions(ALGEBRA)["divided_difference"]
        x = (0, 1)
        self.assertEqual(diff(x, x, 1), 1)
        with self.assertRaisesRegex(ValueError, "singular"):
            diff(x, x, 0)
        for a, b, c, d in product(range(-1, 2), repeat=4):
            for t in (1, 2, Fraction(1, 3)):
                slope = diff((a, b), (c, d), t)
                reflected = diff((a, b), (c, d), -t)
                self.assertEqual((slope + reflected)/2, a*d + b*c)
                self.assertEqual(slope - reflected, 2*t*b*d)

    def test_polynomial_hitting_set(self):
        report = replay(HITTING)
        self.assertEqual(report["full"], dict(tested=124, misses=0, first_miss=None,
                                              points=[0, 1, 2]))
        self.assertEqual(report["short"]["misses"], 4)
        self.assertEqual(report["higher_degree"]["misses"], 4)
        methods = functions(HITTING)
        for d in range(5):
            points = methods["hitting_set"](d)
            self.assertEqual(len(set(points)), d+1)
            self.assertEqual(methods["audit"](d, points)["misses"], 0)
            short = methods["audit"](d, points[:-1])
            # The kernel consists of multiples of the product of the d distinct factors.
            self.assertEqual(short["misses"], 4)
            witness = short["first_miss"]
            self.assertTrue(any(witness))
            roots = [x for x in range(5) if sum(c*x**i for i, c in enumerate(witness)) % 5 == 0]
            self.assertEqual(roots, list(points[:-1]))
        with self.assertRaises(ValueError):
            methods["hitting_set"](5)


class ComputationalExtensions(unittest.TestCase):
    def test_fine_grained_and_parallel_bounds(self):
        report = replay(CHAINS, "reduction_chains")
        self.assertEqual(report["single"]["work"], "29/10")
        self.assertEqual(report["batch"]["work"], "3")
        self.assertEqual(report["batch"]["depth"], "2")
        methods = functions(CHAINS, "reduction_chains")
        edge, compose = methods["Edge"], methods["compose"]
        # n^2 queries of size n^3 each spawn n^3 calls of size n^6.
        first = edge(size=3, calls=2, rounds=1, parameter_k=2)
        second = edge(size=2, calls=1, parameter_n=1, parameter_k=3)
        result = compose([first, second], 2, 1)
        self.assertEqual(result, dict(work="17", depth="7", parameter_n="3", parameter_k="6"))
        self.assertEqual(compose([edge(local_work=4)], 2, 1)["work"], "4")
        with self.assertRaisesRegex(ValueError, "edge 0"):
            compose([edge(rounds=2, calls=1)], 2, 1)
        with self.assertRaises(ValueError):
            compose([edge(size=0.1)], 2, 1)

    def test_gap_and_error(self):
        methods = functions(CHAINS, "reduction_chains")
        gap, failure = methods["preserves_gap"], methods["failure_bound"]
        self.assertTrue(gap(8, 3, 8, 3))
        self.assertFalse(gap(7, 2, 8, 3))
        self.assertFalse(gap(9, 4, 8, 3))
        self.assertEqual(failure([(3, "0.01"), (2, "0.04")], "0.02"), Fraction(1, 4))
        self.assertEqual(failure([(100, 0)], "0.4"), 1)
        with self.assertRaises(ValueError):
            failure([(-1, 0)], 0)

    def test_effective_separation_and_cutoff(self):
        report = replay(EFFECTIVE, "effective_arithmetic")
        self.assertEqual(report["last"], 1 << 20)
        self.assertEqual(report["close"]["sign"], -1)
        self.assertEqual(report["equal"], dict(sign=0, bits=0))
        methods = functions(EFFECTIVE, "effective_arithmetic")
        for n in range(100):
            self.assertEqual(methods["cutoff"](n), sum(i*i <= n for i in range(1, n+1)))
        for d, p, q in product(range(1, 20), range(32), range(1, 12)):
            row = methods["compare_root"](d, p, q)
            delta = d*q*q - p*p
            self.assertEqual(row["sign"], (delta > 0) - (delta < 0))
            if delta:
                scale = 1 << row["bits"]
                self.assertLessEqual(row["lower"]**2, d*scale*scale)
                self.assertGreater(row["upper"]**2, d*scale*scale)
                self.assertFalse(row["lower"]*q <= p*scale <= row["upper"]*q)


if __name__ == "__main__":
    unittest.main()
