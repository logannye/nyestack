"""Check stationary currents against exact ordered pairs and projected paths."""

from fractions import Fraction
import itertools
import runpy
from types import ModuleType
from unittest.mock import patch
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


class CurrentTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.router = SKILLS / "engineering-mode"
        self.runner = self.router / "scripts/science.py"
        self.skill = SKILLS / "analyze-nonequilibrium-systems"
        self.plan = json.loads((self.skill / "examples/problem.json").read_bytes())
        self.s = self.plan["system"]
        self.replay = json.loads((self.skill / "examples/evidence.json").read_bytes())

    def run_check(self, status="verified", *extra):
        for name, obj in ((self.skill.name, self.plan), ("evidence", self.replay)):
            (self.root / (name + ".json")).write_text(json.dumps(obj))
        outcome = subprocess.run([sys.executable, "-IB", self.runner, self.skill.name, self.skill.name + ".json", "evidence.json", *extra],
                                 cwd=self.root, text=True, capture_output=True, timeout=15)
        self.assertEqual(outcome.returncode, {"verified": 0, "invalid": 2}.get(status, 1), outcome)
        if status == "invalid":
            self.assertNotIn("Traceback", outcome.stderr)
            self.assertFalse(outcome.stdout)
            return outcome.stderr
        report = json.loads(outcome.stdout)
        self.assertEqual(report["status"], status, report)
        self.assertEqual(report["skill"], self.skill.name)
        self.assertEqual(report["runner_sha256"], sha256(self.runner.read_bytes()).hexdigest())
        self.assertEqual(report["problem_sha256"], sha256((self.root / (self.skill.name + ".json")).read_bytes()).hexdigest())
        self.assertEqual(report["evidence_sha256"], sha256((self.root / "evidence.json").read_bytes()).hexdigest())
        return report

    def test_same_population_opposite_directions(self):
        data = self.run_check()["details"]
        self.assertEqual(data["state"]["witness"], dict(edge=[0, 1], forward="1/4", reverse="1/12", net="1/6"))
        self.assertEqual(data["observed"]["pairs"], [["0", "1/3"], ["1/3", "1/3"]])
        self.s["transition"] = list(map(list, zip(*self.s["transition"])))
        reverse = self.run_check()["details"]
        self.assertEqual(reverse["observed"], data["observed"])
        self.assertEqual(reverse["state"]["currents"][0][1], "-1/6")
        self.s["transition"] = [[0 if i == j else "1/2" for i in range(3)] for j in range(3)]
        symmetric = self.run_check("refuted")["details"]
        self.assertTrue(symmetric["balanced"])
        self.plan["claim"]["balanced"] = True
        self.run_check()

    def test_nonstationary_claim_and_unsupported_edges(self):
        self.s["initial"] = [1, 0, 0]
        result = self.run_check("refuted")["details"]
        self.assertFalse(result["stationary"])
        self.assertEqual([result[k] for k in ("state", "before", "after")], [0, "1", "0"])
        self.s["transition"][0] = [1, 0, 0]
        self.plan["claim"]["balanced"] = True
        self.assertIsNone(self.run_check()["details"]["state"]["witness"])

    def test_exact_tiny_current_and_orientation(self):
        scale = 10**30
        p, q = f"{scale+1}/{2*scale}", f"{scale-1}/{2*scale}"
        self.s.update(symbols=[2, 1, 0], transition=[[0, p, q], [q, 0, p], [p, q, 0]])
        self.plan["claim"]["visible"] = True
        report = self.run_check()["details"]
        self.assertEqual(report["state"]["currents"][0][1], f"1/{3*scale}")
        self.assertEqual(report["observed"]["currents"][0][1], f"-1/{3*scale}")

    def test_binary_sensors_and_permutations(self):
        science = ModuleType("science")
        science.__dict__.update(runpy.run_path(str(self.runner)))
        with patch.dict(sys.modules, science=science):
            check, _ = science.load_checker(self.skill.name)
        for weights in itertools.product(range(4), repeat=3):
            total = sum(weights)
            if not total:
                continue
            self.s["transition"] = [[str(Fraction(weights[(j - i) % 3], total)) for j in range(3)] for i in range(3)]
            for labels in itertools.product(range(3), repeat=3):
                k = len(set(labels))
                if max(labels) >= k:
                    continue
                self.s["symbols"] = list(labels)
                balanced = weights[1] == weights[2]
                self.plan["claim"] = dict(balanced=balanced, visible=k == 3 and not balanced)
                status, details = check(self.plan, self.replay)
                self.assertEqual(status, "verified")
                counts = [[0] * k for _ in range(k)]
                for start in range(3):
                    for step, count in enumerate(weights):
                        counts[labels[start]][labels[(start + step) % 3]] += count
                expected = [[str(Fraction(x, 3 * total)) for x in row] for row in counts]
                self.assertEqual(details["observed"]["pairs"], expected)

    def test_limit_and_malformed_controls(self):
        for field, value in (("kind", "ring"), ("initial", [1, 1, -1]), ("symbols", [0, 0, 2]),
                             ("transition", [[1, 0, 0], [0, True, 0], [0, 0, 1]])):
            old = self.s[field]
            self.s[field] = value
            self.assertIn(field, self.run_check("invalid"))
            self.s[field] = old
        denominators = [2**95, 3**60, 5**41, 7**33, 11**27, 13**25]
        rows = [[f"1/{n}", f"{n-1}/{n}", 0, 0, 0, 0] for n in denominators]
        self.s.update(initial=[1, 0, 0, 0, 0, 0], transition=rows, symbols=list(range(6)))
        self.assertIn("512", self.run_check("unresolved")["details"]["reason"])
        self.plan["claim"]["visible"] = 0
        self.assertIn("visible", self.run_check("invalid"))

    def test_hidden_flux_mutation(self):
        script = self.root / self.skill.name / "scripts/check.py"
        script.parent.mkdir(parents=True)
        runner = self.root / "engineering-mode/scripts/science.py"
        runner.parent.mkdir(parents=True)
        runner.write_bytes(self.runner.read_bytes())
        self.runner = runner
        source = (self.skill / "scripts/check.py").read_text()
        script.write_text(source.replace("observed = describe(projected)", "observed = describe(pairs)"))
        self.assertEqual(self.run_check("refuted")["details"]["mismatches"], ["visible"])
        script.write_text(source.replace("describe(projected)", "describe(projected[:])"))
        self.run_check()


if __name__ == "__main__":
    unittest.main()
