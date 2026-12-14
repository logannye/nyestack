"""Exercise sweep order, training-only selection and exact ties through the science CLI."""

from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
SKILL = SKILLS / "test-critical-phenomena"


def sweeps(*rates):
    def row(a, b):
        return [[[x, y] for _ in range(3)] for x, y in ((a, b), (1, 2), (b - a, b))]
    return dict(forward=[row(*rate) for rate in rates], reverse=[row(*rate)[::-1] for rate in rates])


class CriticalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.problem = json.loads((SKILL / "examples/problem.json").read_bytes())
        self.system = self.problem["system"]
        self.claim = self.problem["claim"]
        self.evidence = json.loads((SKILL / "examples/evidence.json").read_bytes())

    def replay(self, expected="verified", runner=RUNNER):
        for name, data in (("plan", self.problem), ("runs", self.evidence)):
            (self.root / name).write_text(json.dumps(data))
        proc = subprocess.run([sys.executable, "-IB", runner, SKILL.name, "plan", "runs"], cwd=self.root,
                              text=True, capture_output=True, timeout=15)
        self.assertEqual(proc.returncode, {"invalid": 2, "verified": 0}.get(expected, 1), proc)
        if expected == "invalid":
            self.assertFalse(proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)
            return proc.stderr
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], expected)
        script = runner.parents[2] / SKILL.name / "scripts/check.py"
        self.assertEqual(result["checker_sha256"], hashlib.sha256(script.read_bytes()).hexdigest())
        return result["details"]

    def test_example_and_steep_smooth_control(self):
        result = self.replay()
        self.assertEqual(result["reserved"], ["1/10", "1/2", "9/10"])
        for row in result["protocols"].values():
            self.assertEqual(row["smooth"]["reserved_mse"], "0")
            self.assertEqual(row["scaling"]["reserved_mse"], "24/7225")
        self.system["slopes"].append(9999)
        self.evidence = sweeps(*[(1, 20000)] * 3)
        self.assertEqual(self.replay()["protocols"]["forward_short"]["smooth"]["slope"], 9999)
        self.claim["winner"] = "scaling"
        self.assertEqual(self.replay("refuted")["winner"], "smooth")

    def test_sharpening_and_reserved_data_do_not_change_fits(self):
        self.claim["winner"] = "scaling"
        self.system["slopes"] = [4, 2, 1]
        self.evidence = sweeps((1, 4), (1, 6), (1, 10))
        initial = self.replay()["protocols"]["forward_short"]
        self.assertEqual(initial["scaling"]["reserved_mse"], "0")
        self.assertEqual(initial["smooth"]["training_mse"]["1"], initial["smooth"]["training_mse"]["2"])
        self.assertEqual(initial["smooth"]["slope"], 1)
        self.evidence = sweeps((1, 4), (1, 6), (1, 4))
        altered = self.replay("refuted")["protocols"]["forward_short"]
        for family in ("smooth", "scaling"):
            for key in ("slope", "forecast", "training_mse"):
                self.assertEqual(initial[family][key], altered[family][key])
        self.assertEqual(altered["winner"], "smooth")

    def test_tied_forecasts_have_no_strict_winner(self):
        self.evidence = sweeps((1, 4), (1, 4), (7, 40))
        self.claim.update(winner="tie", robust=False)
        self.assertTrue(all(p["winner"] == "tie" for p in self.replay()["protocols"].values()))
        self.claim["robust"] = True
        self.replay("refuted")
        for delta, winner in ((1, "smooth"), (-1, "scaling")):
            self.claim["winner"] = winner
            self.evidence = sweeps((1, 4), (1, 4), (175000000 + delta, 10**9))
            self.replay()

    def test_reverse_and_longer_settling_change_the_verdict(self):
        self.evidence["reverse"][-1] = sweeps((1, 34))["reverse"][0]
        result = self.replay("refuted")
        self.assertEqual(result["winner"], "smooth")
        self.assertEqual(result["protocols"]["reverse_long"]["winner"], "scaling")
        self.assertFalse(result["robust"])
        self.evidence = sweeps((1, 10), (1, 10), (1, 10))
        self.evidence["forward"][-1][0][1] = [0, 90]
        self.evidence["forward"][-1][2][1] = [90, 90]
        self.claim.update(winner="scaling", robust=False)
        outcome = self.replay()
        self.assertEqual(outcome["protocols"]["forward_short"]["observations"][-1], ["1/100", "1/2", "99/100"])
        self.assertEqual(outcome["reserved"], ["1/10", "1/2", "9/10"])
        self.assertEqual(outcome["protocols"]["forward_long"]["winner"], "smooth")

    def test_null_never_masks_malformed_evidence(self):
        self.evidence["forward"][0][0][0] = None
        self.assertEqual(self.replay("unresolved")["missing"], "evidence.forward[0][0][0]")
        cell = self.evidence["reverse"][-1][-1]
        for pair in ([0, 0], [2, 1], [-1, 1], [False, 4], [1, True], [1], [1, None], {}):
            cell[-1] = pair
            self.assertIn("evidence.reverse[2][2][2]", self.replay("invalid"))
        cell.pop()
        self.assertIn("evidence.reverse[2][2]", self.replay("invalid"))
        self.evidence = sweeps(*[(1, 4)] * 3)
        self.assertEqual(self.replay()["reserved"], ["1/4", "1/2", "3/4"])
        self.evidence["reverse"][0][0][2] = None
        self.replay("unresolved")

    def test_invalid_contract(self):
        for obj, key, value, path in (
            (self.claim, "robust", 1, "claim.robust"), (self.claim, "winner", [], "claim.winner"),
            (self.claim, "extra", 0, "claim"), (self.evidence, "slope", 4, "evidence"),
            (self.system, "version", True, "system.version"), (self.system, "sizes", [1, 1, 2], "system.sizes"),
            (self.system, "sizes", [0, 8, 16], "system.sizes"), (self.system, "sizes", [4], "system.sizes"),
            (self.system, "controls", [0, 1, 2], "system.controls"),
            (self.system, "controls", [-1, 2, 1], "system.controls"),
            (self.system, "slopes", [2, 2], "system.slopes"), (self.system, "slopes", [1.0], "replace decimals"),
            (self.system, "settle", [1, 1], "system.settle"), (self.system, "settle", [1, 3], "evidence.forward"),
        ):
            with self.subTest(key=key, value=value):
                old = obj.get(key)
                obj[key] = value
                self.assertIn(path, self.replay("invalid"))
                if old is None:
                    del obj[key]
                else:
                    obj[key] = old

    def test_independent_integer_counts_and_all_slope_losses(self):
        self.system.update(sizes=[2, 3, 5], controls=[-2, 0, 1], slopes=[3, 0, -2, 1], settle=[0, 2])
        for d, rows in enumerate(self.evidence.values()):
            for i, row in enumerate(rows):
                for j, trace in enumerate(row):
                    trace[:] = [[(i + 2*j + 3*t + d) % 7, 6 + t] for t in range(4)]
        self.claim.update(winner="tie", robust=True)
        protocols = self.replay("refuted")["protocols"]
        self.assertEqual(len(protocols), 4)
        for name, protocol in protocols.items():
            direction, label = name.split("_")
            start = 0 if label == "short" else 2
            for family in ("scaling", "smooth"):
                model = protocol[family]
                by_slope = {}
                reserved = {}
                for k in (-2, 0, 1, 3):
                    error = []
                    for size, row in zip((2, 3, 5), self.evidence[direction]):
                        for g, trace in zip((-2, 0, 1) if direction == "forward" else (1, 0, -2), row):
                            n = size if family == "scaling" else 2
                            d = 2 + abs(g*k*n)
                            p = Fraction(1, d) if g*k <= 0 else 1 - Fraction(1, d)
                            a = sum(tick[0] for tick in trace[start:])
                            b = sum(tick[1] for tick in trace[start:])
                            error.append((p*b - a)**2 / b**2)
                    by_slope[k] = sum(error[:6]) / 6
                    reserved[k] = sum(error[6:]) / 3
                best = min(by_slope, key=by_slope.get)
                self.assertEqual(model["training_mse"], {str(k): str(v) for k, v in by_slope.items()})
                self.assertEqual(model["slope"], best)
                self.assertEqual(model["reserved_mse"], str(reserved[best]))

    def test_leaked_reserved_size_changes_winner(self):
        self.evidence = sweeps((1, 4), (1, 6), (1, 6))
        self.assertEqual(self.replay("refuted")["winner"], "scaling")
        runner = self.root / "engineering-mode/scripts/science.py"
        runner.parent.mkdir(parents=True)
        runner.write_bytes(RUNNER.read_bytes())
        script = self.root / SKILL.name / "scripts/check.py"
        script.parent.mkdir(parents=True)
        source = (SKILL / "scripts/check.py").read_text()
        script.write_text(source.replace("fit(observations[:-1],", "fit(observations,"))
        self.assertEqual(self.replay(runner=runner)["winner"], "smooth")
        script.write_text(source.replace("observations[:-1]", "observations[:len(observations)-1]"))
        self.assertEqual(self.replay("refuted", runner)["winner"], "scaling")


if __name__ == "__main__":
    unittest.main()
