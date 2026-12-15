"""Replay the seven arithmetic and algebra guides against independent finite oracles."""

from fractions import Fraction
from itertools import product
import json
from math import gcd, isqrt
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


def replay(name):
    """Exercise the command from an isolated copy with only the documented prerequisites."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / name
        shutil.copytree(SKILLS / name, root)
        command = "python3 -IB scripts/example.py"
        if command not in (root / "SKILL.md").read_text(encoding="utf-8"):
            raise AssertionError(f"{name}: update the guide and its example replay command together")
        raw = subprocess.check_output([sys.executable, "-IB", "scripts/example.py"],
                                      cwd=root, timeout=10)
        return json.loads(raw)


def functions(name):
    return run_path(str(SKILLS / name / "scripts/example.py"))


class ArithmeticReductions(unittest.TestCase):
    def test_cancellation_can_lose_lifts(self):
        result = replay("prove-arithmetic-reductions")
        self.assertEqual(result["reduced"], [4])
        self.assertEqual(result["lifted"], [4, 9, 14])
        self.assertEqual(result["unchanged_modulus"], [9])
        self.assertEqual(result["obstructed"], [])

    def test_congruences_cover_every_class(self):
        lift = functions("prove-arithmetic-reductions")["lift"]
        for m in range(1, 19):
            for a, b in product(range(-m, m + 1), repeat=2):
                expected = [x for x in range(m) if (a * x - b) % m == 0]
                self.assertEqual(lift(a, b, m), expected, (a, b, m))
        with self.assertRaisesRegex(ValueError, "positive"):
            lift(1, 0, 0)

    def test_different_primes_can_use_different_factors(self):
        name = "analyze-local-global-obstructions"
        result = replay(name)
        self.assertEqual(result["radicands"], [13, 17, 221])
        self.assertEqual(result["modulus"], 15)
        self.assertEqual(result["factor_roots"], [[], [], []])
        self.assertEqual(result["product_roots"], [1, 4, 11, 14])
        self.assertEqual(result["integer_roots"], [])
        self.assertEqual(result["control_roots"], [5])
        self.assertEqual(result["moduli"], [1, 120])
        self.assertEqual(result["missing"], [])
        local = functions(name)
        for modulus in range(1, 121):
            # Expand the polynomial in x² to test the implementation's product.
            expected = [x for x in range(modulus)
                        if (x**6 - 251*x**4 + 6851*x*x - 48841) % modulus == 0]
            self.assertTrue(expected, modulus)
            self.assertEqual(local["roots"](result["radicands"], modulus), expected, modulus)
        self.assertEqual(local["roots"]([2], 3), [])
        self.assertEqual(local["nonnegative_integer_roots"]([-1, 0, 9, 9, 10]), [0, 3])

    def test_moving_modulus(self):
        name = "bound-arithmetic-sums"
        rows = replay(name)
        self.assertEqual([(r["length"], r["modulus"]) for r in rows],
                         [(n, q) for n in (4, 6, 8, 10) for q in (4, 2 * n)])
        for row in rows:
            n, q = row["length"], row["modulus"]
            expected = sum(2*(i % q) - (q-1) for i in range(n))
            self.assertEqual(row["error"], expected)
            if q == 2*n:
                self.assertEqual(expected, -(n**2))
        estimate = functions(name)["estimate"]
        for q in range(2, 19):
            errors = []
            for n in range(3*q + 1):
                total = sum(2*(i % q) for i in range(n))
                main = n*(q-1)
                result = estimate(n, q)
                self.assertEqual((result["total"], result["main"], result["error"]),
                                 (total, main, total - main), (n, q))
                errors.append(abs(total - main))
                self.assertLessEqual(errors[-1], result["bound"])
            self.assertEqual(max(errors), q*q // 4)
        with self.assertRaisesRegex(ValueError, "modulus"):
            estimate(10, 1)

    def test_sieve_weights_and_first_surviving_composite(self):
        name = "audit-sieve-arguments"
        rows = replay(name)
        self.assertEqual([r["upper"] for r in rows], [120, 121])
        self.assertEqual([r["survivors"] for r in rows], [26, 27])
        self.assertEqual([r["primes"] for r in rows], [26, 26])
        report = functions(name)["report"]
        # A survivor can be recognized by a gcd. Generate composites independently.
        composites = {a*b for a in range(2, 23) for b in range(a, 501//a + 1)}
        for upper in (11, 12, 29, 30, 119, 120, 121, 142, 143, 210, 500):
            row = report(upper)
            interval = range(11, upper + 1)
            survivors = sum(gcd(n, 210) == 1 for n in interval)
            self.assertEqual(row["survivors"], survivors)
            self.assertEqual(row["primes"], sum(n not in composites for n in interval))
            weights = row["truncations"]
            self.assertEqual(len(weights), 5)
            self.assertEqual(weights[0], len(interval))
            self.assertEqual(weights[-1], survivors)
            for j, weight in enumerate(weights):
                self.assertGreaterEqual((-1)**j * (weight - survivors), 0, (upper, j))
        self.assertEqual(rows[0]["truncations"], [110, -20, 34, 26, 26])
        with self.assertRaisesRegex(ValueError, "11"):
            report(10)

    def test_approximation_separation_and_dependent_control(self):
        name = "bound-diophantine-approximation"
        result = replay(name)
        pairs = result["sqrt_two"]
        self.assertEqual(len(pairs), 8)
        self.assertEqual(result["sqrt_four_at_two"], 0)
        self.assertEqual([r["q"] for r in pairs], [1, 2, 5, 12, 29, 70, 169, 408])
        for index, row in enumerate(pairs):
            p, q = row["p"], row["q"]
            self.assertEqual(p, isqrt(2*q*q) + index % 2)
            self.assertEqual(row["norm"], (-1)**(index + 1))
            self.assertEqual(gcd(p, q), 1)
            self.assertEqual(row["gcd"], 1)
            # Square positive rational endpoints to compare against sqrt(2) exactly.
            sign = row["norm"]
            center = Fraction(p, q)
            near = center - Fraction(sign, 4*q*q)
            far = center - Fraction(sign, 2*q*q)
            self.assertGreater(sign * (near**2 - 2), 0)
            self.assertLess(sign * (far**2 - 2), 0)
        norm = functions(name)["norm"]
        self.assertEqual(norm(2, 1, 4), 0)
        self.assertEqual(norm(2, 1, 3), 1)


class AlgebraicComparisons(unittest.TestCase):
    def test_cyclic_map_does_not_always_descend(self):
        name = "compare-algebraic-structures"
        bad, quotient, iso = replay(name)
        self.assertFalse(bad["well_defined"])
        self.assertEqual(bad["disagreeing_images"], [0, 4])
        self.assertNotIn("kernel", bad)
        self.assertEqual(quotient["kernel"], [0, 2])
        self.assertEqual(quotient["image"], [0, 3])
        self.assertFalse(quotient["isomorphism"])
        self.assertTrue(iso["isomorphism"])
        self.assertEqual([iso["table"][y] for y in iso["table"]], list(range(6)))

    def test_cyclic_homomorphism_criterion_by_addition_table(self):
        compare = functions("compare-algebraic-structures")["compare"]
        for m, n, u in product(range(1, 10), range(1, 10), range(-9, 10)):
            row = compare(m, n, u)
            images = [u * i % n for i in range(m)]
            addition = all(images[(a + b) % m] == (images[a] + images[b]) % n
                           for a, b in product(range(m), repeat=2))
            # In the trivial source 1 and 0 are the same class.
            valid = addition and images[1 % m] == u % n
            self.assertEqual(row["well_defined"], valid, (m, n, u))
            if valid:
                self.assertEqual(row["table"], images)
                self.assertEqual(row["isomorphism"], sorted(images) == list(range(n)))
                for y in range(n):
                    count = images.count(y)
                    self.assertEqual(count, len(row["kernel"]) if y in row["image"] else 0)
        with self.assertRaisesRegex(ValueError, "positive"):
            compare(0, 3, 2)

    def test_swap_action_changes_splitting_with_characteristic(self):
        name = "decompose-representations"
        rows = replay(name)
        self.assertEqual([r["characteristic"] for r in rows], [2, 3])
        for row in rows:
            p = row["characteristic"]
            diagonal = {(i, i) for i in range(p)}
            opposite = {(i, -i % p) for i in range(p)}
            lines = [{tuple(x) for x in line} for line in row["invariant_lines"]]
            self.assertCountEqual(lines, [diagonal] if p == 2 else [diagonal, opposite])
            self.assertEqual(row["splits_into_lines"], (-2) % p != 0)
            self.assertEqual(row["swap_fixed"], p)
            self.assertEqual(row["identity_fixed"], p*p)
            self.assertEqual(row["swap_trace"], 0)
            self.assertEqual(row["identity_trace"], 2 % p)
        with self.assertRaisesRegex(ValueError, "F2"):
            functions(name)["analyze"](4)
