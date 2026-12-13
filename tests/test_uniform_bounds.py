"""Public CLI outcomes for conditional estimates in powers of a and log(1/a)."""

from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills" / "prove-uniform-bounds"
SCRIPT = SKILL / "scripts" / "bounds.py"
EXAMPLE = SKILL / "examples" / "example.json"


def given(name, upper=None, lower=None):
    step = {"op": "given", "id": name, "family": "F", "uniform": True}
    if upper is not None:
        step["upper"] = upper
    if lower is not None:
        step["lower"] = lower
    return step


def case(*steps, target=(0, 0)):
    return {"family": "F", "steps": steps, "goal": {"id": steps[-1]["id"], "upper": target}}


def power(name, base, exponent):
    return {"op": "power", "id": name, "arg": base, "exponent": exponent}


def combine(name, op, *args):
    return {"op": op, "id": name, "args": args}


def run_cli(content=None):
    return subprocess.run([sys.executable, "-IB", str(SCRIPT), str(EXAMPLE) if content is None else "-"],
                          input=content, capture_output=True, timeout=10, cwd=SKILL)


class UniformBounds(unittest.TestCase):
    def report(self, data, expected):
        proc = run_cli(json.dumps(data).encode() if data is not None else None)
        self.assertEqual((proc.returncode, proc.stderr), (0, b""), proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["result"], expected, result)
        self.assertIn("Conditional", result["scope"])
        if expected != "sufficient":
            self.assertTrue(result["repair"])
        return result

    def invalid(self, data, location):
        proc = run_cli(data if isinstance(data, bytes) else json.dumps(data).encode())
        self.assertEqual((proc.returncode, proc.stdout), (2, b""), proc.stderr)
        self.assertNotIn(b"Traceback", proc.stderr)
        self.assertIn(location, proc.stderr.decode())

    def test_worked_derivation_and_stronger_neighbors(self):
        report = self.report(None, "inconclusive")
        self.assertEqual(report["shortfall"], ["4", "0"])
        self.assertEqual([row["upper"] for row in report["trace"]],
                         [[str(p), "0"] for p in (6, 6, 8, 12, -4)])
        self.assertIsNone(report["trace"][-1]["lower"])
        self.assertEqual(report["trace"][-1]["depends_on"], ["U", "D"])
        loss = report["first_obstruction"]
        self.assertEqual((loss["id"], loss["need"], loss["relative_need"]), ("U", ["12", "0"], ["6", "0"]))
        example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(self.report(example, "inconclusive"), report)
        example["steps"][2]["lower"] = [2, 0]
        self.assertEqual(self.report(example, "refuted")["trace"][-1]["lower"], ["-4", "0"])
        example["steps"][2].update(upper=[6, 0], lower=[6, 0])
        self.assertIsNone(self.report(example, "sufficient")["first_obstruction"])

    def test_logs_and_power_precedence(self):
        data = case(given("X", [0, "1/3"]))
        self.assertEqual(self.report(data, "inconclusive")["shortfall"], ["0", "1/3"])
        self.report(case(given("X", [0, "-1/3"])), "sufficient")
        self.report(case(given("X", [0, 0]), target=[0, -1]), "inconclusive")
        self.report(case(given("X", [0, 1]), target=[0, 1]), "sufficient")
        self.report(case(given("X", lower=[0, "1/3"])), "refuted")
        self.report(case(given("X", ["1/1000000000000000000", 900])), "sufficient")
        self.report(case(given("X", lower=[-1, -900])), "refuted")

    def test_missing_denominator_and_wrong_family_block_the_path(self):
        for replacement, reason in (({"lower": None}, "missing_positive_lower"),
                                    ({"uniform": False}, "nonuniform"),
                                    ({"family": "other"}, "family_mismatch")):
            data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
            data["steps"][2]["upper"] = [6, 0]
            base = data["steps"][1]
            if "lower" in replacement:
                del base["lower"]
            else:
                base.update(replacement)
            result = self.report(data, "inconclusive")
            self.assertIsNone(result["trace"][-1]["upper"])
            self.assertEqual(result["first_obstruction"]["reason"], reason)
        self.report(case(given("Y", [0, 0]) | {"family": "other"}, given("X", [0, 0])), "sufficient")

    def test_ratio_directions_and_no_assumed_cancellation(self):
        x = given("X", [8, 0], [8, 0])
        y = given("Y", lower=[6, 0])
        ratio = combine("R", "ratio", "X", "Y")
        result = self.report(case(x, y, ratio), "sufficient")
        self.assertEqual(result["trace"][-1]["upper"], ["2", "0"])
        self.assertIsNone(result["trace"][-1]["lower"])
        weak = given("Y", [0, 0], [9, 0])
        issue = self.report(case(x, weak, ratio), "inconclusive")["first_obstruction"]
        self.assertEqual((issue["id"], issue["need"]), ("Y", ["8", "0"]))
        self.report(case(weak, combine("R", "ratio", "Y", "Y")), "inconclusive")
        self.report(case(y, x, ratio), "sufficient")

    def test_signed_powers_and_product(self):
        x = given("X", [1, 2], [3, -4])
        result = self.report(case(x, power("Y", "X", "-1/2"), power("Z", "X", "1/3"),
                                  combine("P", "product", "Y", "Z")), "inconclusive")
        self.assertEqual(result["trace"][1]["upper"], ["-3/2", "2"])
        self.assertEqual(result["trace"][1]["lower"], ["-1/2", "-1"])
        self.assertEqual(result["trace"][-1]["upper"], ["-7/6", "8/3"])
        self.assertEqual(result["trace"][-1]["lower"], ["1/2", "-7/3"])
        for exponent in (0, "-2/3"):
            res = self.report(case(given("X", [1, 0]), power("Y", "X", exponent)), "inconclusive")
            self.assertEqual(res["first_obstruction"]["reason"], "missing_positive_lower")
        self.report(case(x, power("Y", "X", 0)), "sufficient")
        self.report(case(given("X", lower=[1, 0]), power("Y", "X", "-1/3")), "inconclusive")
        self.report(case(given("X", lower=[1, 0]), power("Y", "X", "1/3")), "inconclusive")

    def test_sum_signs_and_lost_directions(self):
        x = given("X", [0, 3], [0, 1])
        y = given("Y", [0, 2], [0, 1])
        result = self.report(case(x, y, combine("S", "sum", "Y", "X")), "refuted")
        self.assertEqual(result["trace"][-1]["upper"], ["0", "3"])
        signed = combine("S", "signed_sum", "X", "Y")
        result = self.report(case(x, y, signed), "inconclusive")
        self.assertEqual(result["first_obstruction"]["reason"], "triangle_only")
        self.assertIsNone(result["trace"][-1]["lower"])
        self.report(case(x, y, signed, combine("P", "product", "S", "S")), "inconclusive")
        self.report(case(x, y, signed, power("I", "S", -1)), "inconclusive")
        self.report(case(x, given("Y", lower=[1, 0]), combine("S", "sum", "X", "Y")), "refuted")
        self.report(case(given("X", [0, 1]), y, combine("S", "sum", "X", "Y")), "refuted")

    def test_cannot_close_gap_on_one_factor_alone(self):
        x = given("X", [0, 0], [1, 0])
        result = self.report(case(x, power("Z", "X", 0), combine("P", "product", "Z", "X", "X"),
                                  target=["3/2", 0]), "inconclusive")
        self.assertEqual(result["first_obstruction"]["reason"], "joint_loss")

    def test_exact_small_grid_against_substitution_at_a_equals_exp_minus_ten(self):
        # For |p|, |q| <= 1 and integer exponents, exp(10) > 10^2.
        # Substituting 1000 for exp(10) preserves every ordering on this grid.
        grid = list(product((-1, 0, 1), repeat=2))
        rows = [given(f"X{i}", pair, pair) for i, pair in enumerate(grid)]
        scores = [1000 ** (1 - p) * 10 ** (1 + q) for p, q in grid]
        pairs = list(product(range(len(grid)), repeat=2))
        rows.extend(combine(f"S{i}_{j}", "sum", f"X{i}", f"X{j}") for i, j in pairs)
        report = self.report(case(*rows), "sufficient")
        for row, (i, j) in zip(report["trace"][len(grid):], pairs, strict=True):
            expected = list(map(str, grid[i if scores[i] >= scores[j] else j]))
            self.assertEqual((row["upper"], row["lower"]), (expected, expected))

    def test_invalid_shapes_numbers_and_references(self):
        valid = given("X", [1, 0])
        for change, location in (({"uniform": 1}, "uniform"), ({"id": False}, "id"), ({"op": []}, "op"),
                                 ({"upper": [True, 0]}, "upper[0]"), ({"upper": [1]}, "upper"),
                                 ({"upper": [0.5, 2]}, "upper[0]"), ({"upper": ["1/0", 0]}, "upper[0]"),
                                 ({"lower": [1, 1]}, "lower"), ({"lower": [0, -1]}, "lower"),
                                 ({"relative_to": "X"}, "relative_to"), ({"cancel": True}, "cancel")):
            with self.subTest(change=change):
                self.invalid(case(valid | change), f"$.steps[0].{location}")
        self.invalid(case(valid, valid), "$.steps[1].id")
        self.invalid(case(valid, power("P", "X", False)), "$.steps[1].exponent")
        self.invalid(case(valid, combine("R", "ratio", "X")), "$.steps[1].args")
        self.invalid(case(valid, combine("S", "sum", "X", "Y")), "$.steps[1].args[1]")
        for bad in (b"NaN", b"Infinity", b"-Infinity", b"1e400", b"1" * 5000):
            self.invalid(b'{"steps":[{"upper":[' + bad + b',0]}]}', "$.steps[0].upper[0]")
        self.invalid(b'{"goal":{"id":"X","id":"Y"}}', "$.goal.id")
        for bad in (b"{", b"\xff", b"[" * 2000, b" " * 131073):
            self.invalid(bad, "$")

    def test_resource_limits_and_large_exact_cancellation(self):
        big = 99999999999999999999
        self.report(case(given("X", [big, 0]), given("Y", [-big, 0]), combine("S", "product", "X", "Y")),
                    "sufficient")
        self.invalid(case(given("X", [big + 1, 0])), "upper[0]")
        self.invalid(case(*[given(f"X{i}", [1, 0]) for i in range(129)]), "$.steps")
        powers = [power(f"X{i+1}", f"X{i}", big) for i in range(16)]
        self.invalid(case(given("X0", [1, 0]), *powers), "1024 bits")


if __name__ == "__main__":
    unittest.main()
