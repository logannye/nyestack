"""Exercise the public offline scoring command with small, independently checked cohorts."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCORER = (Path(__file__).resolve().parents[1] / "skills/evaluate-system-one-decisions"
          / "scripts/score_binary.py")


class CohortTests(unittest.TestCase):
    """Keep decision counts, calibration, and unavailable readings visible in the report."""

    def run_fixture(self, ids, lines, low="0.25", high="0.75", truth=None):
        """Write isolated input files and invoke the documented CLI so parsing is exercised."""
        with tempfile.TemporaryDirectory() as temp:
            manifest, predictions = Path(temp) / "ids", Path(temp) / "forecasts"
            manifest.write_text("\n".join(ids), encoding="utf-8")
            predictions.write_text("\n".join(lines), encoding="utf-8")
            command = [sys.executable, "-B", str(SCORER), str(manifest),
                       str(predictions), "--low", low, "--high", high]
            if truth is not None:
                source = Path(temp) / "truth"
                source.write_text("\n".join(truth), encoding="utf-8")
                command.extend(["--truth", str(source)])
            return subprocess.run(command, capture_output=True, text=True)

    def test_cutoffs_and_missing(self):
        """Include both cutoffs and a null reading to catch optimism in either denominator."""
        rows = [(False, 0), (True, 0.25), (True, 0.5), (False, 0.75), (True, 1), (False, None)]
        ids = list("abcdef")
        lines = [json.dumps(dict(id=i, label=y, p=p)) for i, (y, p) in zip(ids, rows)]
        process = self.run_fixture(ids, lines[::-1])
        self.assertEqual(process.returncode, 0, process.stderr)
        r = json.loads(process.stdout)
        self.assertEqual((r["labeled_cases"], r["forecasts"], r["automatic"]), (6, 5, 4))
        self.assertEqual(r["outcomes"], dict(true_positive=1, false_positive=1,
                                            true_negative=1, false_negative=1,
                                            review_band=1, missing_prediction=1))
        self.assertAlmostEqual(r["brier_on_available"], (0.5625 + 0.25 + 0.5625) / 5)
        self.assertAlmostEqual(r["automatic_coverage"], 4 / 6)
        self.assertEqual(sum(b["count"] for b in r["calibration_bins"]), 5)
        self.assertEqual(r["calibration_bins"][-1]["mean_p"], 1)

    def test_all_unavailable(self):
        """An outage yields no calibration estimate and zero automatic coverage."""
        r = self.run_fixture(["x"], ['{"id":"x","label":true,"p":null}'])
        self.assertEqual(r.returncode, 0, r.stderr)
        report = json.loads(r.stdout)
        self.assertIsNone(report["brier_on_available"])
        self.assertEqual(report["automatic_coverage"], 0)
        self.assertEqual(report["outcomes"]["missing_prediction"], 1)

    def test_bind_labels(self):
        """A changed reference label must invalidate a paired comparison even if IDs match."""
        good = '{"id":"x","label":true,"p":0.95}'
        truth = ['{"id":"x","label":true}']
        r = self.run_fixture(["x"], [good], truth=truth)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIs(json.loads(r.stdout)["compared_to_frozen_labels"], True)
        self.assertNotEqual(self.run_fixture(["x"], [good.replace("true", "false")], truth=truth).returncode, 0)
        self.assertNotEqual(self.run_fixture(["x"], [good], truth=truth * 2).returncode, 0)

    def test_invalid_cohorts_rejected(self):
        """Invalid identities, missing evidence fields or ambiguous thresholds cannot score green."""
        good = '{"id":"x","label":true,"p":0.5}'
        cases = [
            (["x", "x"], [good]), (["x"], [good, good]), (["x", "y"], [good]),
            (["y"], [good]), (["x"], ['{"id":"x","label":true}']),
            (["x"], ['{"id":"x","label":true,"p":0,"p":1}']),
            (["x"], [good.replace("0.5", "NaN")]), (["x"], [good.replace("0.5", "true")]),
            (["x"], [good.replace("0.5", "1.2")]), (["x"], [good.replace("true", "1")])]
        for ids, lines in cases:
            with self.subTest(ids=ids, lines=lines):
                self.assertNotEqual(self.run_fixture(ids, lines).returncode, 0)
        self.assertNotEqual(self.run_fixture(["x"], [good], low="0.75").returncode, 0)


if __name__ == "__main__":
    unittest.main()
