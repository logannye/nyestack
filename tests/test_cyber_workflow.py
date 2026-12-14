"""Exercise the same system across four separately installed checks from an unrelated directory."""

import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


class LoopTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.router = SKILLS / "engineering-mode"
        self.runner = self.router / "scripts/science.py"
        self.plan = json.loads((self.router / "examples/loop.json").read_bytes())
        self.replay = json.loads((self.router / "examples/replay.json").read_bytes())

    def run_check(self, status="verified", *extra):
        for name, obj in (("loop", self.plan), ("replay", self.replay)):
            (self.root / (name + ".json")).write_text(json.dumps(obj))
        outcome = subprocess.run([sys.executable, "-IB", self.runner, "loop", "loop.json", "replay.json", *extra],
                                 cwd=self.root, text=True, capture_output=True, timeout=15)
        self.assertEqual(outcome.returncode, {"verified": 0, "invalid": 2}.get(status, 1), outcome)
        if status == "invalid":
            self.assertNotIn("Traceback", outcome.stderr)
            self.assertFalse(outcome.stdout)
            return outcome.stderr
        report = json.loads(outcome.stdout)
        self.assertEqual(report["status"], status, report)
        self.assertEqual(report["skill"], "loop")
        self.assertEqual(report["runner_sha256"], sha256(self.runner.read_bytes()).hexdigest())
        self.assertEqual(report["problem_sha256"], sha256((self.root / "loop.json").read_bytes()).hexdigest())
        self.assertEqual(report["evidence_sha256"], sha256((self.root / "replay.json").read_bytes()).hexdigest())
        return report

    def test_same_model_and_action_across_four_claims(self):
        report = self.run_check()
        checks = report["checks"]
        self.assertEqual(set(checks), {"plant", "signals", "law", "limits"})
        canonical = json.dumps(self.plan["system"], sort_keys=True, separators=(",", ":"))
        self.assertEqual(report["system_sha256"], sha256(canonical.encode()).hexdigest())
        for key, result in checks.items():
            self.assertEqual(result["status"], "verified", key)
            self.assertEqual(result["system_sha256"], report["system_sha256"])
            self.assertEqual(result["checker_sha256"],
                             sha256((SKILLS / result["skill"] / "scripts/check.py").read_bytes()).hexdigest())
            self.assertEqual(result["model_sha256"],
                             sha256((self.router / "scripts/cybernetics.py").read_bytes()).hexdigest())
        self.assertEqual(checks["plant"]["details"]["particular_A_B"], [["3/2", "1"]])
        signal = next(c["claim"] for c in self.plan["checks"] if c["id"] == "signals")
        policy = checks["signals"]["details"]["policy"]
        self.assertEqual({tuple(x["observation"]) for x in policy}, {("2",), ("-2",)})
        for x in policy:
            self.assertEqual(signal["menu"][x["action"]], [-int(x["observation"][0])])
        self.assertEqual(checks["law"]["details"]["matrix"], [["1/2"]])
        self.assertEqual(checks["limits"]["details"]["state_max"], ["15/8"])
        self.assertEqual(checks["limits"]["details"]["action_max"], ["17/8"])

    def test_legal_nominal_loop_exceeds_command_limit(self):
        self.plan["system"]["action"] = [2]
        checks = self.run_check("refuted")["checks"]
        self.assertTrue(all(checks[k]["status"] == "verified" for k in ("plant", "signals", "law")))
        self.assertEqual(checks["limits"]["status"], "refuted")
        self.assertEqual(checks["limits"]["details"]["violation"]["bound"], "action")

    def test_controller_identity_and_recorded_model(self):
        old = self.run_check()
        self.plan["system"] = dict(reversed(self.plan["system"].items()))
        self.plan["checks"].reverse()
        self.assertEqual(self.run_check()["system_sha256"], old["system_sha256"])
        self.plan["system"]["K"] = [[0]]
        bad = self.run_check("refuted")
        self.assertNotEqual(bad["system_sha256"], old["system_sha256"])
        self.assertEqual(bad["checks"]["law"]["status"], "refuted")
        self.assertEqual(bad["checks"]["limits"]["status"], "refuted")
        self.assertIn("digest", self.run_check("invalid", "--expect", old["problem_sha256"]))

    def test_no_override_or_omitted_review(self):
        original = copy.deepcopy(self.plan)
        law = self.plan["checks"][2]
        law["system"] = dict(self.plan["system"], K=[[0]])
        self.assertIn("checks[2]", self.run_check("invalid"))
        del law["system"]
        law["claim"].update(mode="synthesize", feasible=True)
        self.assertIn("synthesize separately", self.run_check("invalid"))
        self.plan = original
        self.plan["checks"].append(law)
        law["claim"]["mode"] = "verify"
        self.assertIn("unique", self.run_check("invalid"))
        self.plan["checks"].pop()
        self.replay["signals"] = dict(search=True, menu=[[0]])
        self.assertIn("signals", self.run_check("invalid"))
        del self.replay["signals"]
        self.assertIn("evidence", self.run_check("invalid"))

    def test_single_digest_for_each_input(self):
        receipt = self.run_check()
        good = ["--expect", receipt["problem_sha256"], "--expect-evidence", receipt["evidence_sha256"]]
        self.run_check("verified", *good)
        for flag in good[::2]:
            self.assertIn("repeated " + flag, self.run_check("invalid", flag, "0" * 64, *good))

    def test_shapes_bounds_and_nonphysical_inputs(self):
        system = self.plan["system"]
        for key, value in (("delay", True), ("version", 2), ("noise", [-1]), ("state", [0]),
                           ("A", [[1, 2]]), ("C", [[True]]), ("K", [[10**8 + 1]]),
                           ("disturbance", ["1/99999999"]), ("action", []), ("controller", 0)):
            with self.subTest(field=key):
                self.plan["system"] = dict(system, **{key: value})
                self.assertIn("system", self.run_check("invalid"))

    def test_changed_model_reopens_claim(self):
        report = self.run_check()
        (self.root / "report.json").write_text(json.dumps(report))
        study = self.root / "feedback-study.json"
        study.write_bytes((self.router / "examples/feedback-study.json").read_bytes())
        audit = [sys.executable, "-IB", SKILLS / "audit-paper-claims/scripts/check_research.py"]
        data = json.loads(subprocess.check_output([*audit, "inspect", study], cwd=self.root))
        review = {"claims": {"containment": data["claims"]["containment"]["sha256"]}, "differences": {}}
        (self.root / "review.json").write_text(json.dumps(review))
        args = [*audit, "check", study, "review.json"]
        subprocess.check_output(args, cwd=self.root)
        self.plan["system"]["action"] = [4]
        self.run_check()
        stale = subprocess.run(args, cwd=self.root, capture_output=True)
        self.assertEqual(stale.returncode, 1)
        self.assertEqual(json.loads(stale.stdout)["claims"]["containment"]["status"], "reopen")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--skills":
        SKILLS = Path(sys.argv[2]).resolve()
        del sys.argv[1:]
    unittest.main()
