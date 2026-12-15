"""Exercise the public System One replay command and normalized signal boundaries."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/build-with-system-one"
CHECK = SKILL / "scripts/check_contract.py"
SIGNAL = runpy.run_path(str(CHECK))["signal"]


def fixture(name):
    examples = SKILL / "examples"
    return ((examples / f"{name}.json").read_bytes(),
            (examples / f"{name}-observations.json").read_bytes())


def encoded(value):
    return json.dumps(value, sort_keys=True).encode()


class ReplayTests(unittest.TestCase):
    """Keep the reference fixed when challenging a capture, including its precise bytes."""

    def replay(self, contract, observations):
        with tempfile.TemporaryDirectory() as temp:
            left, right = Path(temp) / "plan.json", Path(temp) / "observations.json"
            left.write_bytes(contract)
            right.write_bytes(observations)
            return subprocess.run([sys.executable, "-IB", str(CHECK), str(left), str(right)],
                                  text=True, capture_output=True)

    def blocked(self, contract, observations, location):
        result = self.replay(contract, observations)
        self.assertEqual(result.returncode, 1, result)
        self.assertEqual(result.stdout, "")
        self.assertIn("Replay blocked", result.stderr)
        self.assertIn(location, result.stderr)
        self.assertIn("rerun check_contract.py", result.stderr)

    def test_shipped_cases_and_reordered_capture(self):
        for name, guards in [
            ("triage", ["authorized", "complete", "current", "fit-for-winner", "low-risk", "vacant"]),
            ("encoder", ["finite", "same-space", "visible"]),
        ]:
            plan, raw = fixture(name)
            other = json.loads(raw)
            other["cases"].reverse()
            for capture in (raw, encoded(other)):
                with self.subTest(name=name, reordered=capture != raw):
                    result = self.replay(plan, capture)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    report = json.loads(result.stdout)
                    self.assertEqual(report["contract_sha256"], sha256(plan).hexdigest())
                    self.assertEqual(report["observations_sha256"], sha256(capture).hexdigest())
                    self.assertEqual(report["isolated_guards"], guards)
                    self.assertEqual((report["cases"], report["use"], report["hold"]),
                                     (len(guards) + 1, 1, len(guards)))

    def test_reject_stale_subject_and_inexact_coverage(self):
        plan, raw = fixture("encoder")
        self.blocked(plan + b" ", raw, "contract_sha256")
        capture = json.loads(raw)
        self.blocked(plan, encoded({**capture, "subject": {**capture["subject"], "model": "v4"}}), "subject")
        rows = capture["cases"]
        for bad in (rows[1:], rows + rows[:1], rows[1:] + [{**rows[0], "id": "replacement"}]):
            with self.subTest(ids=[r["id"] for r in bad]):
                self.blocked(plan, encoded({**capture, "cases": bad}), "cases")

    def test_wrong_binding_or_wrong_consumer_result(self):
        plan, raw = fixture("triage")
        capture = json.loads(raw)
        signals = capture["cases"][0]["signals"]
        for index, field, wrong in [
            (0, "evidence", "triage-negative-1"),
            (0, "signals", {**signals, "fit": 0.1, "risk": 0.9}),
            (0, "signals", {"team": signals["team"], "fit": 0.9}),
            (0, "signals", {**signals, "team": {**signals["team"], "value": "B"}}),
            (0, "effects", []),
            (0, "effects", ["assign-A", "assign-A"]),
            (1, "effects", ["assign-A"]),
            (1, "outcome", "use"),
            (1, "signals", signals),
        ]:
            with self.subTest(index=index, field=field, wrong=wrong):
                altered = deepcopy(capture)
                case = altered["cases"][index]
                case[field] = wrong
                self.blocked(plan, encoded(altered), f"cases[{case['id']}]")

    def test_matching_invalid_references_cannot_clear_replay(self):
        """Change both sides together so neither a digest check nor equality alone can suffice."""
        contract, raw = fixture("encoder")
        for defect, location in [("all held", "cases"), ("joint failures only", "cases"),
                                 ("wrong space", "signals.query"), ("effect on hold", "without-visible")]:
            with self.subTest(defect=defect):
                plan, capture = json.loads(contract), json.loads(raw)
                if defect == "joint failures only":
                    plan["cases"][1]["failed"] = ["visible", "same-space"]
                for doc in (plan, capture):
                    rows = doc["cases"]
                    if defect == "all held":
                        rows.pop(0)
                    elif defect == "wrong space":
                        rows[0]["signals"]["query"]["space"] = "encoder-v2"
                    elif defect == "effect on hold":
                        rows[1]["effects"].append("write")
                update = encoded(plan)
                capture["contract_sha256"] = sha256(update).hexdigest()
                self.blocked(update, encoded(capture), location)

    def test_ambiguous_or_lossy_json(self):
        plan, raw = fixture("triage")
        capture = encoded(json.loads(raw))
        key = b'"risk": 0.1'
        self.assertEqual(capture.count(key), 1)
        for bad in [b'1, "risk": 0.1', b"NaN", b"1e999", b"0.1000000000000000000001"]:
            with self.subTest(bad=bad):
                self.blocked(plan, capture.replace(key, b'"risk": ' + bad), "observations.json")

    def test_same_mean_different_tail(self):
        """A consumer that escalates high scores needs the mass above its threshold."""
        plan, capture = map(json.loads, fixture("triage"))
        plan["outputs"]["severity"] = dict(kind="score", levels=["low", "mid", "high"])
        for doc in (plan, capture):
            doc["cases"][0]["signals"]["severity"] = dict(value=1, mass=dict(low=0, mid=1, high=0))
        contract = encoded(plan)
        capture["contract_sha256"] = sha256(contract).hexdigest()
        baseline = self.replay(contract, encoded(capture))
        self.assertEqual(baseline.returncode, 0, baseline.stderr)
        capture["cases"][0]["signals"]["severity"]["mass"] = dict(low=0.5, mid=0, high=0.5)
        self.blocked(contract, encoded(capture), "cases[success].signals")


class SignalTests(unittest.TestCase):
    def invalid(self, spec, *values):
        for value in values:
            with self.subTest(spec=spec, value=value), self.assertRaisesRegex(ValueError, "reading"):
                SIGNAL(spec, value, "reading")

    def test_numeric_domains(self):
        for kind in ("noul", "probability"):
            spec = {"kind": kind}
            for p in (0, 0.5, 1):
                SIGNAL(spec, p, "reading")
            self.invalid(spec, False, True, None, "0", -0.01, 1.01, float("nan"), float("inf"))
        scalar = dict(kind="scalar", unit="ms", min=-5, max=10)
        for value in (-5, 10):
            SIGNAL(scalar, dict(unit="ms", value=value), "reading")
        self.invalid(scalar, dict(unit="s", value=1), dict(unit="ms", value=11))
        self.invalid({"kind": "unknown"}, 0)

    def test_choice_and_ordered_score(self):
        choice = dict(kind="choice", levels=["a", "b"])
        for winner in ("a", "b"):
            SIGNAL(choice, dict(value=winner, mass={"a": 0.5, "b": 0.5}), "reading")
        self.invalid(choice, dict(value="a", mass={"a": 0.4, "b": 0.6}),
                     dict(value="a", mass={"a": 1}), dict(value="a", mass={"a": 1, "b": 0.1}))
        score = dict(kind="score", levels=["low", "medium", "high"])
        mass = {"high": 0.5, "medium": 0.25, "low": 0.25}
        SIGNAL(score, dict(value=1.25, mass=mass), "reading")
        self.invalid(score, dict(value=1, mass=mass), dict(value=1.25, mass={**mass, "other": 0}))

    def test_box_and_vector(self):
        box = dict(top=0, left=0, bottom=1, right=1, confidence=None)
        SIGNAL({"kind": "box"}, box, "reading")
        self.invalid({"kind": "box"}, {**box, "top": 1}, {**box, "right": 2}, {**box, "confidence": True})
        spec = dict(kind="vector", dimension=2, space="index", metric="cosine")
        vector = dict(space="index", metric="cosine", values=[0, -1])
        SIGNAL(spec, vector, "reading")
        self.invalid(spec, {**vector, "values": [0, 0]}, {**vector, "values": [1]},
                     {**vector, "values": [True, 1]}, {**vector, "metric": "dot"})
        zero = {**vector, "values": [0, 0]}
        SIGNAL({**spec, "metric": "dot"}, {**zero, "metric": "dot"}, "reading")
        self.invalid({**spec, "metric": "Cosine"}, {**zero, "metric": "Cosine"})


if __name__ == "__main__":
    unittest.main()
