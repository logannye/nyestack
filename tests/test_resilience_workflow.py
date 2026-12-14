"""Check a derived chain, safety policies and a fixed-action contract from an unrelated directory."""

import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


class ResilienceTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.router = SKILLS / "engineering-mode"
        self.runner = self.router / "scripts/science.py"
        self.plan = json.loads((self.router / "examples/resilience.json").read_bytes())
        self.replay = json.loads((self.router / "examples/recompute.json").read_bytes())

    def run_check(self, status="verified", *extra):
        for name, obj in (("resilience", self.plan), ("recompute", self.replay)):
            (self.root / (name + ".json")).write_text(json.dumps(obj))
        outcome = subprocess.run([sys.executable, "-IB", self.runner, "resilience", "resilience.json", "recompute.json", *extra],
                                 cwd=self.root, text=True, capture_output=True, timeout=15)
        self.assertEqual(outcome.returncode, {"verified": 0, "invalid": 2}.get(status, 1), outcome)
        if status == "invalid":
            self.assertNotIn("Traceback", outcome.stderr)
            self.assertFalse(outcome.stdout)
            return outcome.stderr
        report = json.loads(outcome.stdout)
        self.assertEqual(report["status"], status, report)
        self.assertEqual(report["skill"], "resilience")
        self.assertEqual(report["runner_sha256"], sha256(self.runner.read_bytes()).hexdigest())
        self.assertEqual(report["problem_sha256"], sha256((self.root / "resilience.json").read_bytes()).hexdigest())
        self.assertEqual(report["evidence_sha256"], sha256((self.root / "recompute.json").read_bytes()).hexdigest())
        return report

    def test_rebuild_every_branch_and_bind_sources(self):
        r = self.run_check()
        checks = r["checks"]
        self.assertEqual(r["study_sha256"], sha256((self.router / "scripts/resilience.py").read_bytes()).hexdigest())
        self.assertEqual(set(checks), {"balance", "shock-0", "shock-1", "clear", "overflow", "fixed", "adaptive"})
        for c in checks.values():
            self.assertEqual(c["status"], "verified")
            self.assertEqual(c["checker_sha256"], sha256((SKILLS / c["skill"] / "scripts/check.py").read_bytes()).hexdigest())
        self.assertEqual(r["capacities"], [4, 1])
        self.assertEqual(checks["shock-1"]["details"]["waves"], [[0], [1], [2]])
        self.assertEqual((r["initial"], r["width"], r["overflow"]), (5, 3, 9))
        self.assertEqual(checks["balance"]["branches"], 36)
        self.assertEqual(checks["balance"]["initial_branches"],
                         [[5, 0, 0, 3, 0, 1, 1], [5, 0, 1, 1, 2, 1, 7],
                          [5, 1, 0, 3, 0, 2, 2], [5, 1, 1, 1, 2, 2, 8]])
        for state, menu in enumerate(r["chain"]["rows"]):
            q, d = divmod(state, 3)
            for a, option in enumerate(menu):
                arrivals = q + d
                destinations = []
                for capacity in [4] * 9 + [1]:
                    backlog = max(0, arrivals - capacity)
                    destinations.append(9 if state == 9 or backlog > 2 else 3 * backlog + a + 1)
                self.assertEqual(option["action"], a)
                self.assertEqual(option["weights"], [destinations.count(k) for k in range(10)])
        digest = sha256(json.dumps(r["chain"], separators=(",", ":"), sort_keys=True).encode()).hexdigest()
        self.assertEqual(r["chain_sha256"], digest)
        for name in ("clear", "overflow", "fixed", "adaptive"):
            self.assertEqual(checks[name]["system_sha256"], digest)
            code = self.router / "scripts/interactions.py"
            self.assertEqual(checks[name]["model_sha256"], sha256(code.read_bytes()).hexdigest())

    def test_eventual_overflow_and_guaranteed_containment_are_separate(self):
        report = self.run_check()
        results = {k: v.get("details") for k, v in report["checks"].items()}
        self.assertEqual(results["clear"]["hit"], "99/100")
        self.assertEqual(results["clear"]["mean_ticks"], "infinite")
        self.assertEqual(results["overflow"]["hit"], "1")
        self.assertEqual(results["overflow"]["mean_ticks"], "1100")
        self.assertEqual(results["fixed"]["kernel"], [])
        self.assertEqual(results["fixed"]["ranks"][5], 2)
        self.assertEqual(results["adaptive"]["kernel"], list(range(8)))
        self.assertEqual(results["adaptive"]["policy"][5], 0)

    def test_contract_cannot_borrow_another_action(self):
        self.plan["contract"] = {"min_clear": "99/100"}
        report = self.run_check("refuted")
        self.assertTrue(all(c["status"] == "verified" for c in report["checks"].values()))
        self.assertEqual(report["contract"], dict(action=1, status="refuted", meets_min_clear=True, contained=False))
        self.plan["claim"].update(action=0, clear="1", overflow="0", fixed=True)
        good = self.run_check()
        self.assertEqual(good["chain_sha256"], report["chain_sha256"])
        self.assertEqual(good["contract"]["status"], "verified")
        self.plan["claim"]["fixed"] = False
        self.assertEqual(self.run_check("refuted")["checks"]["fixed"]["status"], "refuted")

    def test_shared_seeds_and_higher_threshold(self):
        baseline = self.run_check()
        s = self.plan["system"]
        s["shocks"][1]["seeds"] = [0, 1, 2]
        direct = self.run_check()
        self.assertEqual(direct["chain_sha256"], baseline["chain_sha256"])
        self.assertNotEqual(direct["system_sha256"], baseline["system_sha256"])
        self.assertEqual(direct["checks"]["shock-1"]["details"]["waves"], [[0, 1, 2]])
        s["shocks"][1]["seeds"] = [0]
        s["thresholds"][2] = 3
        result = self.run_check("refuted")
        self.assertEqual(result["checks"]["shock-1"]["status"], "refuted")
        self.assertEqual(result["capacities"], [4, 2])
        self.assertNotEqual(result["chain_sha256"], baseline["chain_sha256"])
        self.plan["claim"].update(active=[[], [0, 1]], fixed=True, overflow="0", clear="1")
        self.run_check()

    def test_invalid_models_overrides_and_pins(self):
        original = copy.deepcopy(self.plan)
        baseline = self.run_check()
        for key, value in (("capacity", True), ("initial", [3, 0]), ("admit", [7]), ("shocks", []),
                           ("loss", [1]), ("thresholds", [1] * 9), ("chain", {})):
            self.plan["system"] = dict(original["system"], **{key: value})
            self.assertIn("system", self.run_check("invalid"))
        self.plan = original
        self.plan["system"]["shocks"][1]["weight"] = 0
        self.assertIn("weight", self.run_check("invalid"))
        self.plan["system"]["shocks"][1]["weight"] = 2
        self.assertIn("digest", self.run_check("invalid", "--expect", baseline["problem_sha256"]))
        self.plan["contract"] = {"min_clear": "101/100"}
        self.assertIn("contract", self.run_check("invalid"))
        del self.plan["contract"]
        self.replay["action"] = 0
        self.assertIn("evidence", self.run_check("invalid"))

    def test_unavailable_verifier(self):
        scripts = self.root / "skills/engineering-mode/scripts"
        scripts.mkdir(parents=True)
        for name in ("science.py", "resilience.py", "interactions.py"):
            (scripts / name).write_bytes((self.router / "scripts" / name).read_bytes())
        self.runner = scripts / "science.py"
        self.assertIn("trace-cascades", self.run_check("invalid"))

    def test_changed_model_reopens_claim(self):
        report = self.run_check()
        (self.root / "report.json").write_text(json.dumps(report))
        study = self.root / "resilience-study.json"
        study.write_bytes((self.router / "examples/resilience-study.json").read_bytes())
        audit = [sys.executable, "-IB", SKILLS / "audit-paper-claims/scripts/check_research.py"]
        data = json.loads(subprocess.check_output([*audit, "inspect", study], cwd=self.root))
        review = {"claims": {"review": data["claims"]["review"]["sha256"]}, "differences": {}}
        (self.root / "review.json").write_text(json.dumps(review))
        args = [*audit, "check", study, "review.json"]
        subprocess.check_output(args, cwd=self.root)
        self.plan["system"]["shocks"][1]["seeds"] = [0, 1, 2]
        changed = self.run_check()
        self.assertEqual(changed["chain_sha256"], report["chain_sha256"])
        stale = subprocess.run(args, cwd=self.root, capture_output=True)
        self.assertEqual(stale.returncode, 1)
        self.assertEqual(json.loads(stale.stdout)["claims"]["review"]["status"], "reopen")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--skills":
        SKILLS = Path(sys.argv[2]).resolve()
        del sys.argv[1:]
    unittest.main()
