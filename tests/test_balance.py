import json
import subprocess
import unittest
from fractions import Fraction
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ["python3", "-IB", "skills/validate-scientific-ml/scripts/balance.py"]
FOUR = dict(
    volumes=[0.5, 2, 3, 2], coarse=[2, 1, 1, 1.25], fine=[2, 1, 1, 2],
    radii=[3, 0, 0, 0], predicted=[4, 2, 2, 4], total=10, tolerance=0.5,
    refinement=2, order=2,
)


def run_cli(payload):
    return subprocess.run(
        CLI, cwd=ROOT, input=payload, text=True, capture_output=True, timeout=10
    )


def vertices(lower, upper, total):
    bounds = [{lo, upper[i]} for i, lo in enumerate(lower)]
    for i, lo in enumerate(lower):
        for fixed in product(*(bounds[:i] + bounds[i + 1 :])):
            free = total - sum(fixed)
            if lo <= free <= upper[i]:
                yield fixed[:i] + (free,) + fixed[i:]


class BalanceTests(unittest.TestCase):
    def check_case(self, payload, centers, lower, upper, deployed, worst):
        case = json.loads(payload, parse_float=Fraction)
        result = run_cli(payload)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)
        self.assertEqual(out["centers"], centers.split())
        self.assertEqual(out["lower"], lower.split())
        self.assertEqual(out["upper"], upper.split())
        self.assertEqual(out["deployed"], deployed.split())
        lo, hi, pred = [
            list(map(Fraction, s.split())) for s in (lower, upper, deployed)
        ]

        def discrepancy(masses):
            return sum(abs(x - pred[i]) for i, x in enumerate(masses)) / 2

        maximum = max(map(discrepancy, vertices(lo, hi, case["total"])))
        self.assertEqual(maximum, Fraction(worst))
        self.assertEqual(out["worst"], str(maximum))
        self.assertIs(out["certified"], maximum <= case["tolerance"])
        witness = list(map(Fraction, out["witness"]))
        self.assertEqual(out["witness"], list(map(str, witness)))
        self.assertEqual(len(witness), len(pred))
        self.assertEqual(sum(witness), case["total"])
        for i, mass in enumerate(witness):
            self.assertTrue(lo[i] <= mass <= hi[i], f"witness[{i}] = {mass}")
        self.assertEqual(discrepancy(witness), maximum)

    def test_fractional_center_threshold(self):
        case = dict(FOUR, tolerance=None, reported_centers=[1, 2, 3, 4.5])
        for tol in ("0.49999999999999999999", "0.5", "0.50000000000000000001"):
            with self.subTest(tolerance=tol):
                payload = json.dumps(case).replace("null", tol)
                self.check_case(
                    payload, "1 2 3 9/2", "0 2 3 9/2", "5/2 2 3 9/2", "1 2 3 4", "1/2"
                )

    def test_mixed_signs_and_unequal_volumes(self):
        case = dict(
            volumes=[1, 2, 0.5, 1, 3], coarse=[-6, 1, 2, -15, 1],
            fine=[-0.5, 1, 3, -1, 1], radii=[0.5, 0.5, 2, 1, 1],
            predicted=[0, 2, 1, 4, 1], total=8, tolerance=2, refinement=2, order=3,
        )
        self.check_case(
            json.dumps(case), "2/7 2 11/7 1 3", "0 1 4/7 0 0",
            "11/14 3 18/7 2 6", "0 64/23 8/23 64/23 48/23", "105/23"
        )

    def test_dimension_limits_and_zero_discrepancy(self):
        for n in (0, 1, 12, 13):
            case = dict(
                volumes=[1] * n, coarse=[1] * n, fine=[1] * n, radii=[0] * n,
                predicted=[2] * n, total=max(n, 1), tolerance=0, refinement=8, order=6,
            )
            if n in (1, 12):
                self.check_case(json.dumps(case), *(["1 " * n] * 4), "0")
            else:
                self.check_error(json.dumps(case))

    def check_error(self, payload):
        result = run_cli(payload)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("repair", result.stderr.lower())
        self.assertIn("rerun", result.stderr.lower())
        return result.stderr

    def test_wrong_fourth_center(self):
        error = self.check_error(json.dumps(dict(FOUR, reported_centers=[1, 2, 3, 4])))
        self.assertIn("reported_centers[3]", error)

    def test_malformed_and_infeasible(self):
        self.check_error("{")
        self.check_error('{"total": 1, "total": 1}')
        self.check_error(json.dumps(FOUR).replace("0.5", "NaN", 1))
        self.check_error(json.dumps(FOUR).replace("0.5", "1e-1", 1))
        self.check_error(" " * 65537)
        self.check_error(json.dumps({k: v for k, v in FOUR.items() if k != "total"}))
        for change in (
            dict(extra=0), dict(total=0), dict(total=9), dict(total=13),
            dict(tolerance=-1), dict(total="10"), dict(order=True), dict(order=7),
            dict(refinement=1), dict(refinement=9), dict(fine=[1]), dict(coarse=[]),
            dict(volumes=[0, 2, 3, 2]), dict(radii=[-1, 0, 0, 0]),
            dict(predicted=[-1, 2, 2, 4]), dict(predicted=[0] * 4),
        ):
            with self.subTest(change=change):
                self.check_error(json.dumps(dict(FOUR, **change)))
