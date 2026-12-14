"""Check disclosure, incentives and recorded ancestry from an unrelated directory."""


import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


class AdaptationTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.router = SKILLS / "engineering-mode"
        self.runner = self.router / "scripts/science.py"
        self.plan = json.loads((self.router / "examples/adaptation.json").read_bytes())
        self.replay = json.loads((self.router / "examples/outcomes.json").read_bytes())

    def run_check(self, status="verified", *extra):
        for name, obj in (("adaptation", self.plan), ("outcomes", self.replay)):
            (self.root / (name + ".json")).write_text(json.dumps(obj))
        outcome = subprocess.run([sys.executable, "-IB", self.runner, "adaptation", "adaptation.json", "outcomes.json", *extra],
                                 cwd=self.root, text=True, capture_output=True, timeout=15)
        self.assertEqual(outcome.returncode, {"verified": 0, "invalid": 2}.get(status, 1), outcome)
        if status == "invalid":
            self.assertNotIn("Traceback", outcome.stderr)
            self.assertFalse(outcome.stdout)
            return outcome.stderr
        report = json.loads(outcome.stdout)
        self.assertEqual(report["status"], status, report)
        self.assertEqual(report["skill"], "adaptation")
        self.assertEqual(report["runner_sha256"], sha256(self.runner.read_bytes()).hexdigest())
        self.assertEqual(report["problem_sha256"], sha256((self.root / "adaptation.json").read_bytes()).hexdigest())
        self.assertEqual(report["evidence_sha256"], sha256((self.root / "outcomes.json").read_bytes()).hexdigest())
        return report

    def test_bind_projections_and_first_transition(self):
        report = self.run_check()
        self.assertEqual(report["study_sha256"], sha256((self.router / "scripts/adaptation.py").read_bytes()).hexdigest())
        c = report["checks"]
        self.assertEqual(report["first_transition"], [0, 3])
        self.assertEqual(c["publication"]["details"]["witness"],
                         dict(rules=[0, 1], responses=[0, 3], audit=["5", "1"], proxy=["2", "8"]))
        self.assertEqual(c["game_1"]["details"]["social_optimum"], dict(profile=[0, 0], welfare="10"))
        self.assertEqual(c["game_1"]["details"]["gain"], "0")
        self.assertEqual(c["game_1"]["details"]["welfare"], "2")
        self.assertEqual(c["ancestry"]["details"]["change"], "-4")
        self.assertEqual(c["ancestry"]["details"]["counts"], [0, 2])
        for key in ("hidden", "disclosed"):
            rows = [[0, 1, 0, 0], [0, 1, 0, 0] if key == "hidden" else [3, 0, 0, 0]] * 4
            law = dict(version=1, kind="adaptive", initial=[0]*4, shape=[4, 2, 1, 1], next=rows)
            digest = sha256(json.dumps(law, separators=(",", ":"), sort_keys=True).encode()).hexdigest()
            self.assertEqual(c[key]["system_sha256"], digest)
            self.assertEqual(c[key]["details"]["frozen_policy"]["period"], 1)
        self.assertEqual(c["disclosed"]["details"]["prefix"], [[0]*4])
        for entry in c.values():
            code = SKILLS / entry["skill"] / "scripts/check.py"
            self.assertEqual(entry["checker_sha256"], sha256(code.read_bytes()).hexdigest())

    def test_contract_needs_both_equilibrium_and_outcome(self):
        self.plan["contract"] = {"max_drop": 0}
        report = self.run_check("refuted")
        self.assertTrue(all(r["status"] == "verified" for r in report["checks"].values()))
        self.assertEqual(report["contract"], dict(status="refuted", rule=1, tick=1, response=3, drop="4",
                                                 equilibrium=True, gain="0", max_drop="0"))
        self.plan["contract"]["max_drop"] = "399/100"
        self.run_check("refuted")
        self.plan["contract"]["max_drop"] = 4
        self.assertEqual(self.run_check()["contract"]["status"], "verified")
        self.plan["system"]["payoffs"][1][1][0] = 2
        self.plan["claim"]["equilibrium"][1] = False
        failed = self.run_check("refuted")
        self.assertEqual(failed["contract"]["gain"], "1")
        self.assertTrue(all(r["status"] == "verified" for r in failed["checks"].values()))

    def test_unreachable_rule_and_reversed_ancestry(self):
        self.plan["contract"] = {"max_drop": 0}
        self.plan["system"]["update"][0][0] = 0
        self.plan["claim"].update(disclosed_period=1, diverges=False, within="1")
        self.run_check()
        self.plan["system"]["initial"] = 1
        self.plan["claim"].update(hidden_period=1, between="-1", within="5")
        report = self.run_check("refuted")
        self.assertEqual(report["first_transition"], [3, 0])
        self.assertEqual(report["contract"]["tick"], 0)
        self.assertTrue(all(r["status"] == "verified" for r in report["checks"].values()))

    def test_changing_outcomes_cannot_change_behavior(self):
        baseline = self.run_check()
        self.replay["audit"][3] = [8, 6]
        self.assertIn("digest", self.run_check("invalid", "--expect-evidence", baseline["evidence_sha256"]))
        revised = self.run_check("refuted")
        self.assertEqual(revised["system_sha256"], baseline["system_sha256"])
        self.assertFalse(revised["checks"]["publication"]["details"]["diverges"])
        for key in ("hidden", "disclosed"):
            self.assertEqual(revised["checks"][key], baseline["checks"][key])
        for key in ("game_0", "game_1"):
            self.assertEqual(revised["checks"][key]["details"]["gain"], "0")
        self.plan["claim"].update(diverges=False, within="3", optimal=[False, True])
        self.plan["contract"] = {"max_drop": 0}
        self.run_check()

    def test_missing_ancestry_and_stale_pins(self):
        baseline = self.run_check()
        self.plan["contract"] = {"max_drop": 4}
        self.assertIn("digest", self.run_check("invalid", "--expect", baseline["problem_sha256"]))
        self.replay["parents"][0] = None
        self.assertEqual(self.run_check("unresolved")["contract"]["status"], "verified")
        self.plan["contract"]["max_drop"] = 0
        denied = self.run_check("refuted")
        self.assertEqual(denied["contract"]["drop"], "4")
        self.assertEqual(denied["checks"]["ancestry"]["status"], "unresolved")
        del self.plan["contract"]
        self.plan["claim"]["diverges"] = False
        self.run_check("refuted")

    def test_asymmetric_profile_with_equal_welfare(self):
        self.plan["system"].update(disclosed=[1], update=[[0]*4], payoffs=[[[0, 1], [0, 0], [0, 0], [0, 0]]])
        self.plan["claim"].update(disclosed_period=1, diverges=False, equilibrium=[True],
                                  optimal=[True], between=0, within=0)
        self.replay = dict(audit=[[0, 0]]*4, parents=[None, 1])
        self.plan["contract"] = {"max_drop": 0}
        report = self.run_check("refuted")
        self.assertEqual(report["contract"]["gain"], "1")
        self.assertEqual(report["checks"]["game_0"]["details"]["witness"]["player"], 1)

    def test_no_injection_or_partial_install(self):
        for section, key, value in [("system", "audit", []), ("system", "initial", True),
                                    ("claim", "optimal", [True, 0]), ("system", "payoffs", [[]]),
                                    ("claim", "between", "3/0"), ("system", "disclosed", [0, -1])]:
            before = copy.deepcopy(self.plan)
            self.plan[section][key] = value
            self.assertIn(":", self.run_check("invalid"))
            self.plan = before
        self.plan["contract"] = {"max_drop": -1}
        self.assertIn("max_drop", self.run_check("invalid"))
        del self.plan["contract"]
        scripts = self.root / "skills/engineering-mode/scripts"
        scripts.mkdir(parents=True)
        for name in ("science.py", "adaptation.py"):
            (scripts / name).write_bytes((self.router / "scripts" / name).read_bytes())
        self.runner = scripts / "science.py"
        self.assertIn("study-observer-effects", self.run_check("invalid"))

    def test_changed_model_reopens_claim(self):
        report = self.run_check()
        (self.root / "report.json").write_text(json.dumps(report))
        study = self.root / "adaptation-study.json"
        study.write_bytes((self.router / "examples/adaptation-study.json").read_bytes())
        audit = [sys.executable, "-IB", SKILLS / "audit-paper-claims/scripts/check_research.py"]
        data = json.loads(subprocess.check_output([*audit, "inspect", study], cwd=self.root))
        review = {"claims": {"review": data["claims"]["review"]["sha256"]}, "differences": {}}
        (self.root / "review.json").write_text(json.dumps(review))
        args = [*audit, "check", study, "review.json"]
        subprocess.check_output(args, cwd=self.root)
        self.replay["audit"][1] = [3, 3]
        changed = self.run_check()
        self.assertEqual(changed["system_sha256"], report["system_sha256"])
        stale = subprocess.run(args, cwd=self.root, capture_output=True)
        self.assertEqual(stale.returncode, 1)
        self.assertEqual(json.loads(stale.stdout)["claims"]["review"]["status"], "reopen")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--skills":
        SKILLS = Path(sys.argv[2]).resolve()
        del sys.argv[1:]
    unittest.main()
