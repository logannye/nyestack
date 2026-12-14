"""Check a calibrated ring and its projected sensor from an unrelated directory."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


class OrganizationTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.router = SKILLS / "engineering-mode"
        self.runner = self.router / "scripts/science.py"
        self.plan = json.loads((self.router / "examples/organization.json").read_bytes())
        self.replay = json.loads((self.router / "examples/sweeps.json").read_bytes())

    def run_check(self, status="verified", *extra):
        for name, obj in (("organization", self.plan), ("sweeps", self.replay)):
            (self.root / (name + ".json")).write_text(json.dumps(obj))
        outcome = subprocess.run([sys.executable, "-IB", self.runner, "organization", "organization.json", "sweeps.json", *extra],
                                 cwd=self.root, text=True, capture_output=True, timeout=15)
        self.assertEqual(outcome.returncode, {"verified": 0, "invalid": 2}.get(status, 1), outcome)
        if status == "invalid":
            self.assertNotIn("Traceback", outcome.stderr)
            self.assertFalse(outcome.stdout)
            return outcome.stderr
        report = json.loads(outcome.stdout)
        self.assertEqual(report["status"], status, report)
        self.assertEqual(report["skill"], "organization")
        self.assertEqual(report["runner_sha256"], sha256(self.runner.read_bytes()).hexdigest())
        self.assertEqual(report["problem_sha256"], sha256((self.root / "organization.json").read_bytes()).hexdigest())
        self.assertEqual(report["evidence_sha256"], sha256((self.root / "sweeps.json").read_bytes()).hexdigest())
        return report

    def test_same_counts_feed_all_four_checks(self):
        r = self.run_check()
        self.assertEqual(r["study_sha256"], sha256((self.router / "scripts/organization.py").read_bytes()).hexdigest())
        self.assertEqual(r["clockwise"], "3/4")
        self.assertEqual(r["ring_sha256"], sha256(json.dumps(r["ring"], separators=(",", ":"), sort_keys=True).encode()).hexdigest())
        checks = r["checks"]
        self.assertEqual(set(checks), {"currents", "mechanism", "sweep", "prediction"})
        for c in checks.values():
            path = SKILLS / c["skill"] / "scripts/check.py"
            self.assertEqual(c["checker_sha256"], sha256(path.read_bytes()).hexdigest())
        sweep = checks["sweep"]["details"]
        for protocol in sweep["protocols"].values():
            self.assertEqual(protocol["smooth"]["reserved_mse"], "0")
            self.assertEqual(protocol["scaling"]["reserved_mse"], "3/200")
        current = checks["currents"]["details"]
        self.assertEqual(current["state"]["currents"][0][1], "1/6")
        self.assertEqual(current["observed"]["pairs"], [["0", "1/3"], ["1/3", "1/3"]])
        forecast = checks["prediction"]["details"]
        self.assertEqual(forecast["witness"]["probabilities"], ["0", "1/2"])
        model = checks["mechanism"]["details"]
        self.assertEqual(model["marginals"]["cut"], ["3/4", "3/4"])
        self.assertEqual(model["joint"]["rival"], model["joint"]["agreement"])
        self.assertEqual([model[k] for k in ("agreement", "cut", "restored", "flip", "rival_flip")],
                         ["13/16", "5/8", "13/16", "11/16", "3/16"])

    def full_sensor(self):
        self.plan["system"]["symbols"] = [0, 1, 2]
        self.plan["claim"]["prediction"]["classes"] = 3
        self.plan["claim"]["currents"]["visible"] = True

    def test_prediction_does_not_guarantee_visible_direction(self):
        self.plan["contract"] = dict(min_classes=2, min_current="1/6")
        failed = self.run_check("refuted")
        self.assertTrue(all(c["status"] == "verified" for c in failed["checks"].values()))
        self.assertEqual(failed["contract"], dict(status="refuted", peak="0", enough_classes=True, enough_current=False))
        self.full_sensor()
        fixed = self.run_check()
        self.assertEqual(fixed["contract"]["peak"], "1/6")
        for k in ("sweep", "mechanism"):
            self.assertEqual(fixed["checks"][k], failed["checks"][k])
        self.assertEqual(fixed["ring"]["transition"], failed["ring"]["transition"])
        self.plan["contract"]["min_current"] = "1/4"
        self.assertEqual(self.run_check("refuted")["contract"]["peak"], "1/6")
        self.plan["claim"]["prediction"]["classes"] = 2
        self.plan["contract"]["min_current"] = "1/10"
        self.assertEqual(self.run_check("refuted")["contract"]["status"], "verified")

    def test_forecast_horizons_and_sensor_aliases(self):
        self.plan["system"].update(history=2, horizon=4)
        self.plan["claim"]["prediction"]["classes"] = 3
        report = self.run_check()
        self.assertEqual(report["checks"]["prediction"]["details"]["paths"], 729)
        self.plan["system"]["symbols"] = [0, 0, 0]
        self.plan["claim"]["prediction"]["classes"] = 1
        self.plan["contract"] = dict(min_classes=2, min_current="1/9")
        self.assertFalse(self.run_check("refuted")["contract"]["enough_classes"])

    def test_reverse_and_symmetric_controls(self):
        positive = self.run_check()
        self.plan["system"]["control"] = -1
        negative = self.run_check()
        def details(r):
            return r["checks"]["currents"]["details"]
        self.assertEqual(details(positive)["observed"], details(negative)["observed"])
        self.assertEqual(details(negative)["state"]["currents"][0][1], "-1/6")
        self.plan["system"]["control"] = 0
        self.plan["claim"]["currents"]["balanced"] = True
        self.assertIsNone(details(self.run_check())["state"]["witness"])

    def test_long_window_is_pooled_at_the_reserved_size(self):
        self.plan["system"]["sweep"]["settle"] = [0, 1]
        self.replay["forward"][-1][-1] = [[3, 4], [1, 2], [5, 6]]
        self.assertEqual(self.run_check()["clockwise"], "3/4")
        self.replay["forward"][-1][-1] = [[3, 4], [1, 2], [3, 6]]
        updated = self.run_check("refuted")
        self.assertEqual(updated["clockwise"], "1/2")
        self.assertEqual(updated["checks"]["currents"]["status"], "refuted")

    def test_missing_tick_and_malformed_neighbors(self):
        self.plan["contract"] = dict(min_classes=2, min_current="1/6")
        self.replay["reverse"][0][0][0] = None
        held = self.run_check("unresolved")
        self.assertEqual(held["contract"]["status"], "unresolved")
        self.assertEqual(set(held["checks"]), {"sweep"})
        for obj, key, value in [(self.plan["system"], "control", 5), (self.plan["system"], "history", False),
                                (self.plan["system"], "threshold", "2/1"), (self.plan["contract"], "min_current", 0),
                                (self.plan["claim"]["prediction"], "classes", True)]:
            old = obj[key]
            obj[key] = value
            self.assertIn(key, self.run_check("invalid"))
            obj[key] = old
        self.replay["clockwise"] = "1/2"
        self.assertIn("evidence", self.run_check("invalid"))

    def test_pins_partial_install_and_forged_visible_current(self):
        self.full_sensor()
        self.plan["contract"] = dict(min_classes=3, min_current="1/4")
        receipt = self.run_check("refuted")
        self.assertIn("digest", self.run_check("invalid", "--expect", "0"*64))
        self.assertIn("digest", self.run_check("invalid", "--expect-evidence", "0"*64))
        scripts = self.root / "skills/engineering-mode/scripts"
        scripts.mkdir(parents=True)
        for name in ("science.py", "organization.py"):
            (scripts / name).write_bytes((self.router / "scripts" / name).read_bytes())
        self.runner = scripts / "science.py"
        self.assertIn("test-critical-phenomena", self.run_check("invalid"))
        for check in receipt["checks"].values():
            relative = Path(check["skill"]) / "scripts/check.py"
            script = self.root / "skills" / relative
            script.parent.mkdir(parents=True)
            script.write_bytes((SKILLS / relative).read_bytes())
        target = self.root / "skills/analyze-nonequilibrium-systems/scripts/check.py"
        original = target.read_text()
        anchor = "observed = describe(projected)"
        target.write_text(original.replace(anchor, anchor + """
    observed['currents'] = [[str(2*Fraction(x)) for x in row] for row in observed['currents']]"""))
        self.assertIn("observed currents", self.run_check("invalid"))
        target.write_text(original.replace(anchor, "observed = describe(projected[:])"))
        self.assertEqual(self.run_check("refuted")["contract"]["peak"], "1/6")

    def test_changed_model_reopens_claim(self):
        report = self.run_check()
        (self.root / "report.json").write_text(json.dumps(report))
        study = self.root / "organization-study.json"
        study.write_bytes((self.router / "examples/organization-study.json").read_bytes())
        audit = [sys.executable, "-IB", SKILLS / "audit-paper-claims/scripts/check_research.py"]
        data = json.loads(subprocess.check_output([*audit, "inspect", study], cwd=self.root))
        review = {"claims": {"review": data["claims"]["review"]["sha256"]}, "differences": {}}
        (self.root / "review.json").write_text(json.dumps(review))
        args = [*audit, "check", study, "review.json"]
        subprocess.check_output(args, cwd=self.root)
        self.replay["forward"][0][0][0] = [0, 4]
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
