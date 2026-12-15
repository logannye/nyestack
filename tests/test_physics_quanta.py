"""Exercise the six finite quantum examples alone and across model boundaries."""

from fractions import Fraction
from itertools import combinations, permutations, product
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
if len(sys.argv) == 3 and sys.argv[1] == "--skills":
    SKILLS = Path(sys.argv[2]).resolve()
    del sys.argv[1:]
CHANNELS = "verify-quantum-channels"
DYNAMICS = "analyze-open-quantum-dynamics"
CODES = "verify-quantum-error-correction"
TRUNCATION = "bound-many-body-truncation"
REDUCTIONS = "verify-gauge-reductions"
SYMMETRIES = "audit-quantum-symmetries"


def load(skill):
    return run_path(str(SKILLS / skill / "scripts/example.py"))


def replay(skill):
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / skill
        shutil.copytree(SKILLS / skill, copy)
        guide = copy / "SKILL.md"
        if "python3 -IB scripts/example.py" not in guide.read_text(encoding="utf-8"):
            raise AssertionError(f"{guide}: restore the runnable example command")
        output = subprocess.check_output([sys.executable, "-IB", "scripts/example.py"],
                                         cwd=copy, timeout=10)
        return json.loads(output)


class Channels(unittest.TestCase):
    def test_reference_and_postselection(self):
        report = replay(CHANNELS)
        self.assertEqual(report["transpose"]["negative_minor"], dict(indices=[1, 2], value="-1"))
        self.assertTrue(report["transpose"]["tp"])
        self.assertFalse(report["transpose"]["channel"])
        self.assertTrue(report["bit_flip"]["channel"])
        self.assertTrue(report["postselection"]["cp"])
        self.assertFalse(report["postselection"]["tp"])
        self.assertFalse(report["postselection"]["channel"])

    def test_kraus_order_and_exact_cutoff(self):
        ops = load(CHANNELS)
        # The two reset operators send both basis states to zero and kill coherences.
        j = ops["choi_from_kraus"]([((1, 0), (0, 0)), ((0, 1), (0, 0))])
        self.assertEqual(j, ((1, 0, 0, 0), (0, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 0)))
        self.assertTrue(ops["check"](j)["channel"])
        delta = Fraction(1, 10**30)
        for c in (-1-delta, -1, 0, 1-delta, 1, 1+delta):
            self.assertEqual(ops["check"](ops["dephasing"](c))["channel"], abs(c) <= 1)
        # All proper principal minors are nonnegative at c = -2/5, but 1+3c < 0.
        j = [[1 if i == k else Fraction(-2, 5) for k in range(4)] for i in range(4)]
        self.assertEqual(ops["check"](j)["negative_minor"]["indices"], list(range(4)))
        j[1][3] = 0
        with self.assertRaisesRegex(ValueError, "symmetric"):
            ops["check"](j)
        with self.assertRaisesRegex(ValueError, "Fraction"):
            ops["dephasing"](1.0)

    def test_time_marginals_and_reset(self):
        report = replay(DYNAMICS)
        memory, fresh = report["hidden_memory"], report["independent"]
        self.assertEqual(memory["coherences"], fresh["coherences"])
        self.assertEqual(memory["coherences"], ["1/2", "1/4"])
        self.assertEqual((memory["reset_x"], fresh["reset_x"]), ("3/4", "1/2"))
        self.assertTrue(memory["constant_rate_fit"])
        self.assertFalse(report["repeated"]["constant_rate_fit"])
        self.assertTrue(report["repeated"]["revival"])
        channels = load(CHANNELS)
        two_kicks = load(DYNAMICS)["two_kicks"]
        # Every marginal is a channel. Check divisibility separately at singular times.
        for cuts in combinations(range(7), 3):
            points = (-1, *cuts, 7)
            law = [Fraction(y-x-1, 4) for x, y in zip(points, points[1:])]
            row = two_kicks(law)
            c1, c2 = map(Fraction, row["coherences"])
            self.assertEqual(c1, 1 - 2*sum(law[2:]))
            self.assertEqual(c2, 1 - 2*sum(law[1:3]))
            for c in (c1, c2):
                self.assertTrue(channels["check"](channels["dephasing"](c))["channel"])
            divisible = c2 == 0 if not c1 else channels["check"](
                channels["dephasing"](c2/c1))["channel"]
            self.assertEqual(row["cp_divisible_samples"], divisible)
        with self.assertRaises(ValueError):
            two_kicks([1, 1, 0, -1])


class Codes(unittest.TestCase):
    def test_single_flips_and_correlations(self):
        report = replay(CODES)
        self.assertEqual(report["restricted"]["logical_x"], "0")
        self.assertEqual(report["restricted"]["conflicts"], [])
        self.assertEqual(report["collision"]["conflicts"], [[3, 4]])
        self.assertEqual(report["independent"]["logical_x"], "7/250")
        self.assertEqual(report["correlated"]["logical_x"], "1/10")
        codes = load(CODES)
        for p in (0, Fraction(1, 7), Fraction(1, 2), 1):
            logical = codes["independent"](p)
            self.assertEqual(Fraction(logical["logical_x"]), 3*p*p - 2*p**3)
        with self.assertRaises(ValueError):
            codes["decode"]([1] * 8)

    def test_all_syndromes_and_logical_channel(self):
        decode, channels = load(CODES)["decode"], load(CHANNELS)
        for mask in range(8):
            result = decode([int(i == mask) for i in range(8)])
            self.assertEqual(Fraction(result["logical_x"]), mask.bit_count() >= 2)
        for first, second in combinations(range(8), 2):
            result = decode([Fraction(int(i in (first, second)), 2) for i in range(8)])
            self.assertEqual(bool(result["conflicts"]), (first ^ second) == 7)
        identity = channels["dephasing"](1)
        flip = channels["choi_from_kraus"]([((0, 1), (1, 0))])
        for result in replay(CODES).values():
            p, q = Fraction(result["logical_identity"]), Fraction(result["logical_x"])
            j = [[p*x+q*y for x, y in zip(r, s)] for r, s in zip(identity, flip)]
            self.assertTrue(channels["check"](j)["channel"])


class Truncation(unittest.TestCase):
    def test_gap_and_observable(self):
        report = replay(TRUNCATION)
        self.assertEqual(report["missing"]["ritz_gap"], "4")
        self.assertEqual(report["retained"]["ritz_gap"], "1")
        self.assertEqual(report["missing"]["full_gap"], "1")
        tail = report["tail"]
        self.assertEqual(tail["observable_error"], "24/25")
        self.assertLess(Fraction(tail["discarded_weight"]), Fraction(tail["observable_error"]))
        self.assertLessEqual(Fraction(tail["observable_error"]), Fraction(tail["norm_bound"]))
        funcs = load(TRUNCATION)
        for levels in permutations([0, 1, 4, 7]):
            row = funcs["diagonal"](levels, [0, 1])
            self.assertTrue(all(Fraction(x) >= Fraction(y) for x, y in zip(row["ritz"], row["full"])))
        with self.assertRaises(ValueError):
            funcs["diagonal"]([0, 1], [0, 0])
        with self.assertRaises(ValueError):
            funcs["schmidt"](1, 1)

    def test_block_bound_by_positive_shift(self):
        enclosure = load(TRUNCATION)["enclosure"]
        self.assertEqual(enclosure(0, 4, 1), ["-1/4", "0"])
        for e, separation, b in product(range(-1, 2), (1, 4), (0, 1, Fraction(3, 7))):
            d = e + separation
            lower, upper = map(Fraction, enclosure(e, d, b))
            self.assertEqual(upper, e)
            self.assertLessEqual(lower, e)
            self.assertGreaterEqual((e-lower)*(d-lower) - b*b, 0)
        with self.assertRaises(ValueError):
            enclosure(1, 1, 0)


class Symmetries(unittest.TestCase):
    def test_charge_and_orbit_coverage(self):
        report = replay(REDUCTIONS)
        self.assertEqual(report["interior"], dict(gauss=True, valid=True, orbits=4))
        self.assertEqual(report["change_charge"]["observables"], [[0, 0, 0], [0, 1, 1]])
        self.assertEqual(report["incomplete"]["defect"], "missed copy")
        self.assertEqual(report["bad_step"]["defect"], "evolution")
        reduction = load(REDUCTIONS)["reduction"]
        escape = reduction((1, 1, 0, 0), lambda x: (x[0], x[1], 0, 1))
        self.assertEqual(escape["defect"], "evolution leaves constraint surface")
        for shift in product((0, 1), repeat=4):
            row = reduction(shift)
            self.assertEqual(row["gauss"], shift[2] == shift[3])
            self.assertEqual(row["valid"], shift == (1, 1, 0, 0))
        with self.assertRaises(ValueError):
            reduction((0, 0, 0, 2))

    def test_local_anomalies(self):
        report = replay(SYMMETRIES)
        self.assertEqual(report["chiral"]["linear"], [0])
        self.assertEqual(report["chiral"]["cubic"], {"000": -6})
        self.assertTrue(report["paired"]["local_cancellation"])
        self.assertFalse(report["mixed"]["local_cancellation"])
        self.assertEqual(report["mixed"]["cubic"], {"000": 0, "001": 4, "011": 0, "111": 0})
        coefficients = load(SYMMETRIES)["coefficients"]
        for charge in product((-2, 0, 1), repeat=3):
            pair = coefficients([("L", 3, charge), ("R", 3, charge)])
            self.assertTrue(pair["local_cancellation"])
            right = coefficients([("R", 2, charge)])
            conjugate = coefficients([("L", 2, [-x for x in charge])])
            self.assertEqual(right, conjugate)
        with self.assertRaises(ValueError):
            coefficients([("L", 1, [1, 2]), ("L", 1, [-1])])


if __name__ == "__main__":
    unittest.main()
