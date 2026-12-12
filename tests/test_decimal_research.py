"""Exercise the public paired comparison CLI with hand-calculated loss contrasts."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/audit-paper-claims"


class DecimalStudy(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "records"
        shutil.copytree(SKILL / "examples", self.root)
        self.study = json.loads((self.root / "transfer.json").read_text())
        self.spec = self.study["comparisons"]["loss"]
        self.metric = self.spec["metric"]
        self.record = json.loads((self.root / "losses.json").read_text())
        self.candidate = self.record["attempts"][1]["outcome"]

    def run_cli(self, command="inspect", code=0, review=None):
        (self.root / "transfer.json").write_text(json.dumps(self.study, sort_keys=True))
        (self.root / "losses.json").write_text(json.dumps(self.record))
        args = [command, "transfer.json"]
        if review is not None:
            (self.root / "review.json").write_text(json.dumps(review))
            args.append("review.json")
        result = subprocess.run([sys.executable, "-IB", str(SKILL / "scripts/check_research.py"), *args],
                                cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stderr if code == 2 else json.loads(result.stdout)

    def freeze(self):
        self.record["plan_sha256"] = self.run_cli("plan")["plan_sha256"]["loss"]

    def test_missed_margin_guard_and_current_review_can_coexist(self):
        report = self.run_cli()
        result = report["comparisons"]["loss"]
        self.assertEqual(report["status"], "unreviewed")
        self.assertEqual(result["case"], "-1/20")
        self.assertEqual(result["group"], "0")
        self.assertEqual(result["regressions"], ["B"])
        self.assertEqual(result["criterion"], "missed")
        self.assertEqual(result["overlap"], ["A"])
        self.assertEqual(result["metric"]["purpose"], "diagnostic")
        pins = {k: v["sha256"] for k, v in report["claims"].items()}
        review = {"claims": pins, "differences": {"loss": "-1/20"}}
        self.assertEqual(self.run_cli("check", review=review)["status"], "current")
        self.candidate.update(a="0.80", b="1.00")
        stale = self.run_cli("check", 1, review)["claims"]
        self.assertEqual(stale["table"]["status"], "reopen")
        self.assertEqual(stale["decision"]["status"], "blocked")

    def test_exact_threshold_both_directions(self):
        self.metric["guard_groups"] = False
        self.freeze()
        self.assertEqual(self.run_cli()["comparisons"]["loss"]["criterion"], "met")
        self.candidate["d"] = "1.100000000000000000000000001"
        self.assertEqual(self.run_cli()["comparisons"]["loss"]["criterion"], "missed")
        self.metric.update(direction="higher", scale="absolute", margin="0.10")
        self.freeze()
        self.candidate.update(dict.fromkeys("abcd", "1.10"))
        result = self.run_cli()["comparisons"]["loss"]
        self.assertEqual((result["difference"], result["criterion"]), ("1/10", "met"))

    def test_relative_margin_uses_weighted_baseline(self):
        self.spec["weight"] = "group"
        self.freeze()
        self.record["attempts"][0]["outcome"]["d"] = "3"
        self.candidate["d"] = "2.90"
        result = self.run_cli()["comparisons"]["loss"]
        self.assertEqual((result["baseline"], result["required_gain"], result["criterion"]), ("2", "1/10", "met"))
        self.record["attempts"][0]["outcome"]["d"] = "-1"
        self.assertIn("positive baseline", self.run_cli(code=1)["errors"]["loss"])

    def test_diagnostic_cannot_be_relabelled_as_confirmation(self):
        self.metric["purpose"] = "confirmation"
        self.assertIn("another plan", self.run_cli(code=1)["errors"]["loss"])
        self.freeze()
        self.assertIn("incomplete", self.run_cli(code=1)["errors"]["loss"])
        self.record["exposure"]["coverage"] = "complete"
        self.assertIn("overlap", self.run_cli(code=1)["errors"]["loss"])
        self.record["exposure"]["seen_sources"] = []
        self.assertEqual(self.run_cli()["comparisons"]["loss"]["coverage"], "complete")

    def test_protocol_drift_and_missing_case_block_claim(self):
        self.candidate.pop("b")
        self.assertIn("['b']", self.run_cli(code=1)["errors"]["loss"])
        self.candidate["b"] = "0.90"
        protocol = self.root / "transfer.md"
        protocol.write_text(protocol.read_text() + "Changed.\n")
        self.assertIn("another plan", self.run_cli(code=1)["errors"]["loss"])
        protocol.unlink()
        self.assertEqual(self.run_cli(code=1)["claims"]["table"]["status"], "blocked")

    def test_decimal_syntax_or_invalid_plan(self):
        for bad in (True, 1, 0.9, "1e0", "01", "NaN", "1/3", "9" * 31):
            with self.subTest(bad=bad):
                self.candidate["c"] = bad
                self.assertIn("attempts[1].c", self.run_cli(code=1)["errors"]["loss"])
        self.metric["margin"] = "-0.01"
        self.assertIn("nonnegative", self.run_cli("plan", 2))
        self.metric.update(margin="0", guard_groups=1)
        self.assertIn("boolean", self.run_cli("plan", 2))


if __name__ == "__main__":
    unittest.main()
