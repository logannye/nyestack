"""Check physical equivalence, rational certificates and their finite scope."""

from fractions import Fraction
from itertools import product
from pathlib import Path
from runpy import run_path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1] / "skills"
if len(sys.argv) == 3 and sys.argv[1] == "--skills":
    ROOT = Path(sys.argv[2]).resolve()
    del sys.argv[1:]

SDP = run_path(str(ROOT / "certify-optimization/scripts/semidefinite.py"))
DUAL = run_path(str(ROOT / "compare-algebraic-structures/scripts/physical_duality.py"))
CHANNEL = run_path(str(ROOT / "verify-quantum-channels/scripts/example.py"))
I = [[1, 0], [0, 1]]
C = [[0, 1], [1, 0]]


class PhysicsExtensions(unittest.TestCase):
    def test_all_small_symmetric_matrices_against_principal_minors(self):
        for a, b, c, d, e, f in product(range(-1, 3), repeat=6):
            m = [[a, b, c], [b, d, e], [c, e, f]]
            det = a*d*f + 2*b*c*e - a*e*e - d*c*c - f*b*b
            expected = min(a, d, f, a*d-b*b, a*f-c*c, d*f-e*e, det) >= 0
            self.assertEqual(SDP["psd"](m), expected, m)

    def test_bounds_on_original_objective(self):
        certify = SDP["certify"]
        x = [["1/2"] * 2 for _ in range(2)]
        self.assertEqual(certify(C, [I], [1], x=x, y=[1]), dict(lower=1, upper=1, optimal=True))
        self.assertEqual(certify(C, [I], [1], x=x), dict(lower=1, upper=None, optimal=False))
        self.assertEqual(certify(C, [I], [1], y=[1]), dict(lower=None, upper=1, optimal=False))
        self.assertEqual(certify(C, [I], [1], x=x, y=[2]), dict(lower=1, upper=2, optimal=False))
        with self.assertRaisesRegex(ValueError, "slack"):
            certify(C, [I], [1], y=[1 - Fraction(1, 10**12)])
        with self.assertRaisesRegex(ValueError, "Equality 0"):
            certify(C, [I], [2], x=x, y=[1])
        with self.assertRaisesRegex(ValueError, "Primal"):
            certify(C, [I], [0], x=C)
        for payload in (dict(y=[True]), dict(y=[1.0]), dict(y=[]), dict(x=[[1]]),
                        dict(x=[[1, 0], [1, 0]]), {}):
            with self.assertRaises(ValueError):
                certify(C, [I], [1], **payload)

    def test_choi_minor_and_schur_checks_agree(self):
        for c in [Fraction(i, 4) for i in range(-6, 7)]:
            j = CHANNEL["dephasing"](c)
            self.assertEqual(CHANNEL["check"](j)["cp"], abs(c) <= 1)
            self.assertEqual(SDP["psd"](j), abs(c) <= 1)
        self.assertFalse(SDP["psd"](CHANNEL["transpose_choi"]()))

    def test_postselection_excludes_trace_amplification(self):
        for row, valid in [([1, 0], True), ([2, 0], False), ([1, 1], False)]:
            actual = CHANNEL["check"](CHANNEL["choi_from_kraus"]([[row, [0, 0]]]))
            self.assertTrue(actual["cp"])
            self.assertFalse(actual["channel"])
            self.assertEqual(actual["branch"], valid)

    def test_product_and_boundary_are_independent(self):
        check = DUAL["check"]
        self.assertTrue(check()["equivalent"])
        bad = check(reverse=True)
        self.assertEqual(bad["failed_pair"], ["E00", "E01"])
        self.assertFalse(bad["equivalent"])
        self.assertEqual([k for k, v in bad["checks"].items() if not v], ["product"])
        self.assertTrue(check(diagonal=True, reverse=True)["equivalent"])
        sector = check(target_boundary=0)
        self.assertEqual([k for k, v in sector["checks"].items() if not v], ["boundary"])
        self.assertFalse(sector["equivalent"])
        for option in (dict(diagonal="false"), dict(reverse=1), dict(target_boundary=True)):
            with self.assertRaises(ValueError):
                check(**option)


if __name__ == "__main__":
    unittest.main()
