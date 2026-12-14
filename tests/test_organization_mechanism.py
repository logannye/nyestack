"""Check copying and a common drive against independent mixture formulas."""

from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch


SKILLS = Path(__file__).resolve().parents[1] / "skills"
SKILL = SKILLS / "test-emergent-mechanisms"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"


class MechanismTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.problem = json.loads((SKILL / "examples/problem.json").read_bytes())
        self.system = self.problem["system"]
        self.claim = self.problem["claim"]
        self.evidence = json.loads((SKILL / "examples/evidence.json").read_bytes())

    def replay(self, status="verified", runner=RUNNER):
        for name, data in (("problem.json", self.problem), ("evidence.json", self.evidence)):
            (self.root / name).write_text(json.dumps(data))
        proc = subprocess.run([sys.executable, "-IB", runner, SKILL.name, "problem.json", "evidence.json"],
                              cwd=self.root, text=True, capture_output=True, timeout=15)
        self.assertEqual(proc.returncode, {"verified": 0, "invalid": 2}.get(status, 1), proc)
        if status == "invalid":
            self.assertNotIn("Traceback", proc.stderr)
            self.assertFalse(proc.stdout)
            return proc.stderr
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], status, report)
        self.assertEqual(report["skill"], SKILL.name)
        paths = dict(runner=runner, checker=runner.parents[2] / SKILL.name / "scripts/check.py",
                     problem=self.root / "problem.json", evidence=self.root / "evidence.json")
        for key, path in paths.items():
            self.assertEqual(report[key + "_sha256"], sha256(path.read_bytes()).hexdigest())
        return report["details"]

    def test_identical_observations_and_different_predictions(self):
        result = self.replay()
        self.assertEqual(result["joint"]["agreement"], ["5/32", "3/32", "3/32", "21/32"])
        self.assertEqual(result["joint"]["agreement"], result["joint"]["rival"])
        self.assertEqual(result["marginals"]["cut"], ["3/4", "3/4"])
        self.assertEqual([result[k] for k in ("agreement", "cut", "restored", "rival", "flip", "rival_flip")],
                         ["13/16", "5/8", "13/16", "13/16", "11/16", "3/16"])
        self.system["threshold"] = "13/16"
        self.replay()
        self.system["threshold"] = "5/8"
        self.assertEqual(self.replay("refuted")["mismatches"], ["necessary"])
        self.claim["necessary"] = False
        self.replay()

    def test_matching_is_optional_and_a_known_failure_decides(self):
        self.claim["flip_match"] = "interaction"
        self.evidence["observed_flip"] = None
        self.assertIsNone(self.replay("unresolved")["flip_match"])
        self.claim["separates"] = False
        self.assertEqual(self.replay("refuted")["mismatches"], ["separates"])
        self.claim["separates"] = True
        self.evidence["observed_flip"] = "11/16"
        self.replay()
        self.evidence["observed_flip"] = "3/16"
        self.assertEqual(self.replay("refuted")["flip_match"], "rival")
        self.evidence["observed_flip"] = 1
        self.assertEqual(self.replay("refuted")["flip_match"], "neither")
        self.system.update(activity="1/2", coupling=0)
        self.claim.update(pattern=False, necessary=False, separates=False, flip_match="both")
        self.evidence["observed_flip"] = "1/2"
        self.replay()

    def test_observation_accepts_full_precision_predictions(self):
        self.system.update(activity="1/100000000000000000", coupling="1/2")
        self.claim["necessary"] = False
        prediction = self.replay()["flip"]
        self.assertGreater(len(prediction.split("/")[0]), 32)
        self.claim["flip_match"] = "interaction"
        self.evidence["observed_flip"] = prediction
        self.replay()
        for value in (True, "1/" + "1"*97, "1/0"):
            self.evidence["observed_flip"] = value
            self.assertIn("observed_flip", self.replay("invalid"))

    def test_invalid_fields_and_values(self):
        for obj, key, value, path in (
                (self.system, "version", True, "system.version"), (self.system, "kind", [], "system.kind"),
                (self.system, "activity", "-1/4", "system.activity"), (self.system, "activity", 0.5, "problem.json"),
                (self.system, "coupling", "1/0", "system.coupling"), (self.system, "coupling", 2, "system.coupling"),
                (self.system, "threshold", "1/" + "9" * 33, "system.threshold"),
                (self.system, "threshold", False, "system.threshold"), (self.system, "cut", 1, "system"),
                (self.claim, "pattern", 1, "claim.pattern"), (self.claim, "extra", False, "claim"),
                (self.evidence, "recompute", 1, "evidence.recompute"), (self.evidence, "agreement", 1, "evidence"),
                (self.evidence, "observed_flip", None, "evidence"), (self.problem, "claim", None, "claim")):
            with self.subTest(key=key, value=value), patch.dict(obj, {key: value}):
                self.assertIn(path, self.replay("invalid"))
        self.claim["flip_match"] = "interaction"
        self.assertIn("observed_flip", self.replay("invalid"))
        self.evidence["observed_flip"] = "4/3"
        self.assertIn("evidence.observed_flip", self.replay("invalid"))
        self.claim["flip_match"] = []
        self.assertIn("claim.flip_match", self.replay("invalid"))

    def test_closed_form_oracle(self):
        science = ModuleType("science")
        science.__dict__.update(runpy.run_path(str(RUNNER)))
        with patch.dict(sys.modules, science=science):
            check, _ = science.load_checker(SKILL.name)
        rates = [Fraction(i, 4) for i in range(5)] + [Fraction(1, 3), Fraction(1, 10**32 - 1)]
        for p, q in product(rates, repeat=2):
            independent = p**2 + (1 - p)**2
            intact = q + (1 - q) * independent
            rival_flip = (1 - q) * 2 * p * (1 - p)
            expected = dict(agreement=(p, p, intact), cut=(p, p, independent),
                            restored=(p, p, intact), rival=(p, p, intact),
                            flip=(1 - p, p + q * (1 - 2 * p), q + rival_flip),
                            rival_flip=(1 - p, p, rival_flip))
            for t in [Fraction(0), Fraction(1), independent, (independent + intact) / 2, intact]:
                if t.denominator >= 10**32:
                    continue
                self.system.update(activity=str(p), coupling=str(q), threshold=str(t))
                self.claim.update(pattern=intact >= t, necessary=independent < t <= intact, separates=q > 0)
                status, result = check(self.problem, self.evidence)
                self.assertEqual(status, "verified", (self.problem, result))
                self.assertEqual(result["flip_contrast"], str(q))
                for name, (a, b, score) in expected.items():
                    self.assertEqual(result[name], str(score))
                    self.assertEqual(result["marginals"][name], [str(a), str(b)])
                    both = (score + a + b - 1) / 2
                    cells = (score - both, b - both, a - both, both)
                    self.assertEqual(result["joint"][name], list(map(str, cells)), (name, p, q))

    def test_challenge_rival_that_follows_the_flipped_action(self):
        runner = self.root / RUNNER.relative_to(SKILLS)
        script = self.root / SKILL.name / "scripts/check.py"
        for path in (runner, script):
            path.parent.mkdir(parents=True)
        runner.write_bytes(RUNNER.read_bytes())
        original = (SKILL / "scripts/check.py").read_text()
        baseline = self.replay()
        script.write_text(original.replace('"rival": x', '"rival": a'))
        mutant = self.replay("refuted", runner)
        self.assertEqual(mutant["mismatches"], ["separates"])
        self.assertEqual(mutant["joint"]["rival"], baseline["joint"]["rival"])
        script.write_text(original.replace("1 - x if flip else x", "x ^ int(flip)"))
        self.assertEqual(self.replay("verified", runner), baseline)
        self.assertEqual(self.replay(), baseline)


if __name__ == "__main__":
    unittest.main()
