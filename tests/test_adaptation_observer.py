"""Compare reachable effects with exhaustive small response maps."""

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


class ObserverTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.router = SKILLS / "engineering-mode"
        self.runner = self.router / "scripts/science.py"
        self.skill = SKILLS / "study-observer-effects"
        self.plan = json.loads((self.skill / "examples/problem.json").read_bytes())
        self.s = self.plan["system"]
        self.replay = json.loads((self.skill / "examples/evidence.json").read_bytes())

    def run_check(self, status="verified", *extra):
        for name, obj in ((self.skill.name, self.plan), ("outcomes", self.replay)):
            (self.root / (name + ".json")).write_text(json.dumps(obj))
        outcome = subprocess.run([sys.executable, "-IB", self.runner, self.skill.name, self.skill.name + ".json", "outcomes.json", *extra],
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
        self.assertEqual(report["evidence_sha256"], sha256((self.root / "outcomes.json").read_bytes()).hexdigest())
        return report

    def test_independent_audit_and_strict_rises(self):
        observed = self.run_check()["details"]
        self.assertEqual(observed["hidden"]["fixed"], [1])
        self.assertEqual(observed["disclosed"]["cycles"], [[0, 1]])
        self.assertEqual(observed["witness"]["audit"], ["5", "1"])
        self.replay["audit"][3] = None
        self.assertEqual(self.run_check("unresolved")["details"]["missing_on_rises"], [3])
        self.replay["audit"][3] = "5/1"
        tied = self.run_check("refuted")["details"]
        for key in ("hidden", "disclosed"):
            self.assertEqual(observed[key], tied[key])
        self.replay["audit"][3] = 1
        self.s["proxy"][3] = 2
        self.run_check("refuted")

    def test_wraparound_and_unreachable_cycle(self):
        self.s.update(initial=1, disclosed=[0, 3, 0, 3], update=[[1]*4, [0]*4, [3]*4, [2]*4])
        self.plan["claim"]["hidden_period"] = 2
        data = self.run_check()["details"]
        self.assertEqual(data["disclosed"]["cycles"], [[0, 1], [2, 3]])
        self.assertEqual(data["witness"]["rules"], [0, 1])
        self.s["disclosed"][0] = 3
        self.assertFalse(self.run_check("refuted")["details"]["diverges"])
        self.plan["claim"]["diverges"] = False
        self.replay["audit"] = [None] * 4
        self.run_check()

    def test_malformed(self):
        for key, value in [("disclosed", [False, 3]), ("proxy", [1, "0/0", 1, 3]),
                           ("initial", -1), ("update", [[0], [2]]), ("hidden", [0, 1]), ("audit", [5, 3, 3, 1])]:
            old = self.s.get(key)
            self.s[key] = value
            self.assertIn("system", self.run_check("invalid"))
            self.s[key] = old
        del self.s["audit"]
        self.plan["claim"]["diverges"] = 1
        self.assertIn("claim.diverges", self.run_check("invalid"))

    def test_all_four_rule_maps(self):
        science = ModuleType("science")
        science.__dict__.update(runpy.run_path(str(self.runner)))
        with patch.dict(sys.modules, science=science):
            check, _ = science.load_checker(self.skill.name)
        self.s.update(disclosed=list(range(4)), proxy=[1, 2, 3, 4])
        self.replay["audit"] = [5, 1, 3, 0]
        for law in itertools.product(range(4), repeat=4):
            self.s["update"] = [[x]*4 for x in law]
            cyclic = set()
            for start in range(4):
                x = start
                for _ in range(4):
                    x = law[x]
                    if x == start:
                        cyclic.add(start)
            for start in range(4):
                path = [start]
                for _ in range(12):
                    path.append(law[path[-1]])
                period = next(i for i in range(1, 5) if path[4] == path[4+i])
                audit = self.replay["audit"]
                lost = any(x < y and audit[x] > audit[y] for x, y in zip(path, path[1:]))
                self.s["initial"] = start
                self.plan["claim"] = dict(hidden_period=period, disclosed_period=period, diverges=lost)
                status, details = check(self.plan, self.replay)
                self.assertEqual(status, "verified")
                self.assertEqual(sorted(sum(details["disclosed"]["cycles"], [])), sorted(cyclic))

    def test_mutant_counts_ties_as_losses(self):
        script = self.root / self.skill.name / "scripts/check.py"
        script.parent.mkdir(parents=True)
        runner = self.root / "engineering-mode/scripts/science.py"
        runner.parent.mkdir(parents=True)
        runner.write_bytes(self.runner.read_bytes())
        script.write_text((self.skill / "scripts/check.py").read_text().replace("audit[a] > audit[b]", "audit[a] >= audit[b]"))
        self.replay["audit"][3] = 5
        self.run_check("refuted")
        self.runner = runner
        self.run_check()


if __name__ == "__main__":
    unittest.main()
