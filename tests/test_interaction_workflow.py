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


class NetworkTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.router = SKILLS / "engineering-mode"
        self.runner = self.router / "scripts/science.py"
        self.plan = json.loads((self.router / "examples/network.json").read_bytes())
        self.replay = json.loads((self.router / "examples/observations.json").read_bytes())

    def run_check(self, status="verified", *extra):
        for name, obj in (("network", self.plan), ("observations", self.replay)):
            (self.root / (name + ".json")).write_text(json.dumps(obj))
        outcome = subprocess.run([sys.executable, "-IB", self.runner, "network", "network.json", "observations.json", *extra],
                                 cwd=self.root, text=True, capture_output=True, timeout=15)
        self.assertEqual(outcome.returncode, {"verified": 0, "invalid": 2}.get(status, 1), outcome)
        if status == "invalid":
            self.assertNotIn("Traceback", outcome.stderr)
            self.assertFalse(outcome.stdout)
            return outcome.stderr
        report = json.loads(outcome.stdout)
        self.assertEqual(report["status"], status, report)
        self.assertEqual(report["skill"], "network")
        self.assertEqual(report["runner_sha256"], sha256(self.runner.read_bytes()).hexdigest())
        self.assertEqual(report["problem_sha256"], sha256((self.root / "network.json").read_bytes()).hexdigest())
        self.assertEqual(report["evidence_sha256"], sha256((self.root / "observations.json").read_bytes()).hexdigest())
        return report

    def test_inspect_both_quotient_predictions(self):
        report = self.run_check()
        checks = report["checks"]
        self.assertEqual(set(checks), {"history", "route", "count", "view", "adjacent", "alternating"})
        for check in checks.values():
            self.assertEqual(check["status"], "verified")
            self.assertEqual(check["system_sha256"], report["system_sha256"])
            model = self.router / "scripts/interactions.py"
            code = SKILLS / check["skill"] / "scripts/check.py"
            self.assertEqual(check["model_sha256"], sha256(model.read_bytes()).hexdigest())
            self.assertEqual(check["checker_sha256"], sha256(code.read_bytes()).hexdigest())
        self.assertEqual(checks["history"]["details"]["probability"], "1/16")
        self.assertEqual(checks["route"]["details"]["arrival"], 2)
        self.assertFalse(checks["count"]["details"]["exact"])
        view = checks["view"]["details"]
        self.assertEqual(view["blocks"], 6)
        self.assertEqual(len(report["transfers"]), 2)
        for t, name, start, value in zip(report["transfers"], ("adjacent", "alternating"), (2, 3), ("1/8", "1/4")):
            self.assertEqual((t["status"], t["reduction"], t["outcome"]), ("verified", "view", name))
            self.assertEqual((t["claim"]["initial"], t["claim"]["targets"]), (start, [0, 5]))
            problem = {"system": view["quotient"], "claim": t["claim"]}
            data = json.dumps(problem, sort_keys=True, separators=(",", ":")).encode()
            self.assertEqual(t["derived_sha256"], sha256(data).hexdigest())
            self.assertEqual(t["reduced"]["checker_sha256"], checks[name]["checker_sha256"])
            for result in (checks[name], t["reduced"]):
                self.assertEqual(result["details"]["hit"], value)

    def test_individual_success_does_not_transfer_a_split_event(self):
        self.plan["checks"][3]["claim"]["partition"] = [0] * 16
        report = self.run_check("refuted")
        self.assertTrue(all(c["status"] == "verified" for c in report["checks"].values()))
        self.assertEqual(len(report["transfers"]), 2)
        for result in report["transfers"]:
            self.assertEqual((result["status"], result["block"]), ("refuted", 0))
            self.assertIn(result["inside"], [0, 15])
            self.assertNotIn(result["outside"], [0, 15])
        del self.plan["transfers"]
        self.assertNotIn("transfers", self.run_check())

    def test_refuted_source_and_false_probability(self):
        self.plan["checks"][3]["claim"]["partition"] = "count"
        report = self.run_check("refuted")
        self.assertEqual(report["transfers"][0]["status"], "unresolved")
        self.plan["checks"][3]["claim"]["partition"] = "count-links"
        self.plan["checks"][4]["claim"]["probability"] = "1/4"
        report = self.run_check("refuted")
        self.assertEqual(report["checks"]["adjacent"]["status"], "refuted")
        self.assertEqual(report["transfers"][0]["reduced"]["status"], "refuted")
        self.assertEqual(report["transfers"][0]["status"], "verified")

    def test_protect_shared_system_and_links(self):
        clean = copy.deepcopy(self.plan)
        for key, value in (("reduction", "count"), ("outcome", "history"), ("outcome", {}),
                           ("reduction", "absent"), ("claim", {}), ("outcome", "alternating")):
            self.plan = copy.deepcopy(clean)
            self.plan["transfers"][0][key] = value
            self.assertIn("transfers", self.run_check("invalid"))
        self.plan = clean
        self.plan["checks"][1]["system"] = self.plan["system"]
        self.assertIn("checks[1]", self.run_check("invalid"))
        del self.plan["checks"][1]["system"]
        del self.replay["route"]
        self.assertIn("evidence", self.run_check("invalid"))

    def test_missing_specialist_never_authorizes_a_partial_result(self):
        scripts = self.root / "skills/engineering-mode/scripts"
        scripts.mkdir(parents=True)
        for file in ("science.py", "interactions.py"):
            (scripts / file).write_bytes((self.router / "scripts" / file).read_bytes())
        self.runner = scripts / "science.py"
        self.assertIn("model-agent-interactions", self.run_check("invalid"))

    def test_pairwise_opportunity_cannot_replace_a_joint_prerequisite(self):
        # A and B each hold one part. C records success only on receiving both.
        self.plan = dict(version=1, system=dict(version=1, kind="agents", inputs=[[0], [1], [0, 1]],
                                              rules=["01", "01", "0001"], schedule="parallel"),
                         checks=[dict(id="path", skill="analyze-interaction-networks",
                                      claim=dict(source=0, target=2, deadline=1, possible=True)),
                                 dict(id="one", skill="model-agent-interactions",
                                      claim=dict(states=[4, 5], legal=False)),
                                 dict(id="both", skill="model-agent-interactions",
                                      claim=dict(states=[6, 7], legal=True))])
        self.replay = {c["id"]: dict(recompute=True) for c in self.plan["checks"]}
        checks = self.run_check()["checks"]
        self.assertEqual(checks["path"]["details"]["arrival"], 1)
        self.assertEqual(checks["one"]["details"]["allowed"], [4])
        self.assertEqual(checks["both"]["details"]["probability"], "1")

    def test_projection_for_an_action_with_exits_and_reentry(self):
        # Under action 1 the target is entered, left and reentered. Action 0 holds.
        rows = [[dict(action=0, reward=0, weights=[int(i == j) for j in range(3)]),
                 dict(action=1, reward=-1, weights=row)]
                for i, row in enumerate(([0, 0, 1], [0, 0, 1], [1, 0, 0]))]
        self.plan = dict(version=1, system=dict(version=1, kind="chain", rows=rows, scale=1, labels=[0, 0, 1]),
                         checks=[dict(id="view", skill="verify-coarse-graining",
                                      claim=dict(partition=[0, 0, 1], exact=True)),
                                 dict(id="visit", skill="analyze-collective-dynamics",
                                      claim=dict(initial=1, targets=[2], action=1, horizon=3,
                                                 event="persist", probability="0"))],
                         transfers=[dict(reduction="view", outcome="visit")])
        self.replay = {c["id"]: dict(recompute=True) for c in self.plan["checks"]}
        result = self.run_check()["transfers"][0]["reduced"]["details"]
        self.assertEqual((result["hit"], result["endpoint"], result["persist"]), ("1", "1", "0"))
        self.assertEqual((result["action"], result["initial"], result["targets"]), (1, 0, [1]))

    def test_changed_model_reopens_claim(self):
        report = self.run_check()
        (self.root / "report.json").write_text(json.dumps(report))
        study = self.root / "network-study.json"
        study.write_bytes((self.router / "examples/network-study.json").read_bytes())
        audit = [sys.executable, "-IB", SKILLS / "audit-paper-claims/scripts/check_research.py"]
        data = json.loads(subprocess.check_output([*audit, "inspect", study], cwd=self.root))
        review = {"claims": {"consensus": data["claims"]["consensus"]["sha256"]}, "differences": {}}
        (self.root / "review.json").write_text(json.dumps(review))
        args = [*audit, "check", study, "review.json"]
        subprocess.check_output(args, cwd=self.root)
        self.plan["system"]["schedule"] = "parallel"
        checks = self.plan["checks"]
        checks[0]["claim"] = dict(states=[12, 9, 3], legal=True)
        checks[2]["claim"]["exact"] = True
        for c in checks[4:]:
            c["claim"]["probability"] = "0"
        self.assertIn("digest", self.run_check("invalid", "--expect", report["problem_sha256"]))
        changed = self.run_check()
        self.assertNotEqual(changed["system_sha256"], report["system_sha256"])
        self.assertEqual(changed["checks"]["adjacent"]["details"]["hit"], "0")
        stale = subprocess.run(args, cwd=self.root, capture_output=True)
        self.assertEqual(stale.returncode, 1)
        self.assertEqual(json.loads(stale.stdout)["claims"]["consensus"]["status"], "reopen")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--skills":
        SKILLS = Path(sys.argv[2]).resolve()
        del sys.argv[1:]
    unittest.main()
