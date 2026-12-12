"""Check the real search CLI against direct set enumeration and independent arithmetic."""

import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/discover-conjectures"


def oracle(rows, features, target, minimum):
    valid = {}
    for flags in itertools.product([False, True], repeat=len(features)):
        terms = frozenset(f for f, take in zip(features, flags) if take)
        support = [r for r in rows.values() if all(r[f] for f in terms)]
        if len(support) >= minimum and all(r[target] for r in support):
            valid[terms] = len(support)
    return {terms: n for terms, n in valid.items() if not any(other < terms for other in valid)}


class ConjectureTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dev = Path(temp.name) / "development.json"
        self.probe = self.dev.with_name("challenge.json")
        for path in (self.dev, self.probe):
            path.write_bytes((SKILL / "examples" / path.name).read_bytes())
        self.study = json.loads(self.dev.read_bytes())
        self.challenge = json.loads(self.probe.read_bytes())

    def invoke(self, probe=False, error=None):
        cmd = [sys.executable, "-IB", SKILL / "scripts/discover.py"]
        args = ["challenge", self.dev, self.probe] if probe else ["mine", self.dev]
        run = subprocess.run(cmd + args, capture_output=True, text=True, timeout=10, cwd=self.dev.parent)
        if error:
            self.assertEqual(run.returncode, 2, run)
            self.assertEqual(run.stdout, "")
            self.assertIn(error, run.stderr)
            self.assertIn("rerun", run.stderr)
            return
        self.assertEqual(run.returncode, 0, run)
        report = json.loads(run.stdout)
        self.assertEqual(report["development_sha256"], hashlib.sha256(self.dev.read_bytes()).hexdigest())
        if probe:
            self.assertEqual(report["challenge_sha256"], hashlib.sha256(self.probe.read_bytes()).hexdigest())
        return report

    def test_shortcut_fails_without_refitting(self):
        for block in [self.study, self.challenge]:
            for key, row in block["rows"].items():
                n = int(key)
                self.assertEqual(row, dict(odd=bool(n % 2), avoids3=bool(n % 3), ends7=n % 10 == 7,
                                           squareOne=pow(n, 2, 24) == 1))
        before = self.invoke()
        self.assertEqual(before["considered"], 7)
        self.assertEqual(before["candidates"], [
            dict(terms=["ends7"], support=2, deletion_witnesses={"ends7": "14"}),
            dict(terms=["avoids3", "odd"], support=3, deletion_witnesses={"avoids3": "9", "odd": "14"})])
        after = self.invoke(True)
        self.assertEqual([rule.pop("challenge") for rule in after["candidates"]], [
            dict(status="refuted", support=1, failures=1, counterexample="27"),
            dict(status="unrefuted", support=2, failures=0, counterexample=None)])
        after.pop("challenge_sha256")
        self.assertEqual(before, after)
        self.challenge["rows"].pop("27")
        self.probe.write_text(json.dumps(self.challenge))
        unused = self.invoke(True)["candidates"][0]["challenge"]
        self.assertEqual(unused, dict(status="unexercised", support=0, failures=0, counterexample=None))

    def test_every_two_feature_truth_table(self):
        bits = (False, True)
        for outputs in itertools.product(bits, repeat=4):
            cases = {str(i): dict(x=x, y=y, z=outputs[i])
                     for i, (x, y) in enumerate(itertools.product(bits, repeat=2))}
            for minimum in (1, 2):
                self.study.update(rows=cases, features=["y", "x"], target="z", min_support=minimum)
                self.dev.write_text(json.dumps(self.study))
                rules = self.invoke()["candidates"]
                expected = oracle(cases, "xy", "z", minimum)
                self.assertEqual(len(rules), len(expected))
                self.assertEqual({frozenset(r["terms"]): r["support"] for r in rules}, expected)
                for r in rules:
                    self.assertCountEqual(r["terms"], r["deletion_witnesses"])
                    for omitted, key in r["deletion_witnesses"].items():
                        self.assertFalse(cases[key]["z"])
                        self.assertFalse(cases[key][omitted])
                        self.assertTrue(all(cases[key][f] for f in r["terms"] if f != omitted))

    def test_budgets_order_and_support(self):
        before = self.invoke()
        self.study["features"].reverse()
        self.dev.write_text(json.dumps(self.study, sort_keys=True))
        self.assertEqual(self.invoke()["candidates"], before["candidates"])
        for key, value, index in [("max_terms", 1, 0), ("min_support", 3, 1)]:
            self.dev.write_text(json.dumps({**self.study, key: value}))
            self.assertEqual(self.invoke()["candidates"], [before["candidates"][index]])

    def test_reject_overlap_and_byte_drift(self):
        self.dev.write_bytes(self.dev.read_bytes() + b" ")
        self.invoke(True, "development_sha256")
        self.dev.write_bytes(self.dev.read_bytes()[:-1])
        self.challenge["rows"]["7"] = self.study["rows"]["7"]
        self.probe.write_text(json.dumps(self.challenge))
        self.invoke(True, "rows.7")
        self.assertEqual(len(self.invoke()["candidates"]), 2)

    def test_reject_ambiguous_observations(self):
        raw = self.dev.read_text()
        for needle, replacement, message in [
            ('"odd": true', '"odd": true, "odd": false', "duplicate JSON key"),
            ('"odd": true', '"odd": 1', "rows.5.odd"),
            ('"odd": true', '"other": true', "rows.5"),
            ('"version": 1', '"version": true', "version"),
            ('"max_terms": 2', '"max_terms": 4', "max_terms"),
            ('"min_support": 2', '"min_support": 0', "min_support"),
            ('"odd"', '"squareOne"', "distinct IDs"),
            ('"odd"', '"ends7"', "distinct IDs")]:
            with self.subTest(replacement=replacement):
                self.dev.write_text(raw.replace(needle, replacement, 1))
                self.invoke(error=message)
        self.dev.write_bytes(b" " * (2 * 1024 * 1024 + 1))
        self.invoke(error="exceeds")
        self.dev.write_text(raw)
        self.invoke(True)


if __name__ == "__main__":
    unittest.main()
