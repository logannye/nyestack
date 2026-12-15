"""Run the field and continuum examples from a checkout or an installed skills tree."""

from fractions import Fraction
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1] / "skills"
if len(sys.argv) == 3 and sys.argv[1] == "--skills":
    ROOT = Path(sys.argv[2]).resolve()


def functions(name):
    return run_path(str(ROOT / name / "scripts/example.py"))


class Fields(unittest.TestCase):
    def example(self, name):
        process = subprocess.run([sys.executable, "-IB", "scripts/example.py"], cwd=ROOT / name,
                                 capture_output=True, text=True, timeout=10)
        self.assertEqual(process.returncode, 0, (name, process.stderr))
        return json.loads(process.stdout)

    def test_infinite_tail_and_strict_contraction(self):
        name = "prove-nonlinear-existence"
        reports = self.example(name)
        self.assertEqual(reports["closed"]["status"], "contraction")
        self.assertEqual(reports["closed"]["image_radius"], "7/64")
        self.assertEqual(reports["coarse"]["status"], "inconclusive")
        self.assertEqual(reports["omitted"]["projected_residual"], "0")
        self.assertEqual(reports["omitted"]["status"], "singular tail")
        check = functions(name)["check"]
        # Y = 1/32, q = 3/4 and r = 1/8 allow equality of the image bound.
        edge = check(3, 2, Fraction(1, 8))
        self.assertEqual(edge["image_radius"], edge["radius"])
        self.assertEqual(edge["status"], "contraction")
        self.assertEqual(check(7, 1, Fraction(1, 4))["status"], "inconclusive")
        self.assertEqual(check(7, Fraction(1, 8), Fraction(1, 8))["lipschitz"], "2")
        with self.assertRaises(ValueError):
            check(7, 1, 0.125)

    def test_moment_fiber_and_support(self):
        name = "validate-kinetic-closures"
        result = self.example(name)
        self.assertEqual(result["obstruction"], dict(measured=[10, 0, 40], flux=[0, 120],
                                                    separates=True, worst_case_error_at_least="60"))
        self.assertEqual(result["restricted"]["prediction"], 16)
        tool = functions(name)
        self.assertFalse(tool["compare"]([-1, 2], [2, -1])["separates"])
        self.assertEqual(tool["restricted"]([-3, 3, 3], 3)["flux"], 27)
        with self.assertRaisesRegex(ValueError, "support"):
            tool["restricted"]([-1] * 8 + [4] * 2)
        with self.assertRaisesRegex(ValueError, "Match"):
            tool["compare"]([-2, 2], [-1, 1])

    def test_interior_cancellation_and_external_boundary(self):
        name = "verify-conservative-discretizations"
        result = self.example(name)
        for case in ("transfer", "injection"):
            self.assertTrue(result[case]["balanced"])
        for case in ("cancellation", "mismatched"):
            self.assertEqual(result[case]["total"], "0")
            self.assertFalse(result[case]["balanced"])
        self.assertEqual(result["cancellation"]["cells"], ["1", "-1"])
        self.assertEqual(result["mismatched"]["cells"], ["0", "0", "0"])
        self.assertEqual(result["mismatched"]["faces"], ["-1", "1"])
        balance = functions(name)["balance"]
        ends = balance([0], [1], [3], [3], [1], 1, 1)
        self.assertEqual(ends["total"], "0")
        self.assertEqual(ends["boundary"], ["2", "2"])
        self.assertFalse(ends["balanced"])
        with self.assertRaisesRegex(ValueError, "per cell"):
            balance([0], [1], [0], [0], [], 0, 0)

    def test_balanced_updates_can_disagree_on_transport(self):
        # One interior face with dt/dx = 1/8. The retained moments alone
        # cannot specify which signed second-moment transfer to use.
        compare = functions("validate-kinetic-closures")["compare"]
        balance = functions("verify-conservative-discretizations")["balance"]
        fiber = compare([-2, 2] * 5, [-1] * 8 + [4] * 2)
        amount = fiber["measured"][2]
        for flux, after in zip(fiber["flux"], ([40, 40], [25, 55])):
            transfer = Fraction(flux, 8)
            args = ([0, transfer], [transfer, 0], [0, 0], 0, 0)
            self.assertTrue(balance([amount]*2, after, *args)["balanced"])
            wrong = [25, 55] if flux == 0 else [40, 40]
            self.assertFalse(balance([amount]*2, wrong, *args)["balanced"])

    def test_coordinate_pole_and_regularity_direction(self):
        name = "verify-spacetime-extensions"
        result = self.example(name)
        self.assertEqual(result["extended"]["determinant"], "-1")
        self.assertEqual(result["original"]["determinant"], "-1")
        self.assertTrue(result["extended"]["smooth_across_zero"])
        self.assertFalse(result["original"]["smooth_across_zero"])
        self.assertFalse(result["no_c2_excludes_c0"])
        self.assertTrue(result["no_c2_excludes_c2"])
        tool = functions(name)
        self.assertTrue(tool["implies"](2, 0, exists=True))
        self.assertFalse(tool["implies"](0, 2, exists=True))
        self.assertTrue(tool["implies"](0, 2, exists=False))
        self.assertTrue(tool["chart"](3, Fraction(-1, 3))["smooth_across_zero"])
        with self.assertRaises(ValueError):
            tool["chart"](0, 1)

    def test_return_time_is_set_by_boundary(self):
        name = "verify-relativistic-evolution"
        result = self.example(name)
        self.assertEqual(result["near"]["arrivals"], ["2", "12"])
        self.assertEqual(result["near"]["earliest_boundary_signal"], 5)
        self.assertEqual(result["near"], result["refined"])
        self.assertEqual(result["far"]["arrivals"], ["2", "16"])
        self.assertEqual(result["outgoing"]["arrivals"], ["2"])
        trace = functions(name)["trace"]
        self.assertEqual(trace(7, source=0, detector=4, resolution=3)["arrivals"], ["4", "10"])
        with self.assertRaises(ValueError):
            trace(3)

    def test_matched_anchor_and_independent_probe(self):
        name = "match-effective-theories"
        result = self.example(name)
        self.assertEqual(result["matched"]["fit_error"], "0")
        self.assertEqual(result["wrong_slope"]["fit_error"], "0")
        self.assertEqual(result["matched"]["probe_error"], "13/360")
        self.assertEqual(result["matched"]["bound"], "23/360")
        self.assertEqual(result["matched"]["status"], "within bound")
        self.assertEqual(result["wrong_slope"]["status"], "violated")
        self.assertEqual(result["unconverted"]["status"], "convert schemes")
        compare = functions(name)["compare"]
        self.assertEqual(compare(1, 0, 0)["status"], "fit only")
        self.assertEqual(compare(1, 0, 1)["status"], "outside overlap")
        # At zero anchor the theoretical bound is attained exactly.
        edge = compare(2, 0, Fraction(1, 2))
        self.assertEqual(edge["probe_error"], "1/12")
        self.assertEqual(edge["status"], "within bound")

    def test_threshold_peak_and_complex_pole(self):
        name = "analyze-scattering-amplitudes"
        result = self.example(name)
        self.assertEqual(result["cusp"]["intensity"], ["4/9", "1", "4/5"])
        self.assertFalse(result["cusp"]["pole_inside_closed_disk"])
        self.assertEqual(result["resonance"], dict(status="simple pole", sheet="continued",
                                                   residue_k=["-1/2", "0"]))
        self.assertEqual(result["wrong_sheet"]["status"], "regular")
        tool = functions(name)
        self.assertTrue(tool["cusp"](1, 1)["pole_inside_closed_disk"])
        self.assertEqual(tool["pole"](1, 0, 0, -1)["residue_k"], ["0", "1"])
        self.assertEqual(tool["pole"](-1, 0, 0, 1)["sheet"], "physical")
        self.assertEqual(tool["pole"](Fraction(1, 4), 1, 0, Fraction(-1, 2))["status"],
                         "multiple pole")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]] if sys.argv[1:2] == ["--skills"] else None)
