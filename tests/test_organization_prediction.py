"""Check exact conditional laws through the installed science CLI."""

from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
SKILL = SKILLS / "measure-predictive-complexity"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"


def forward(source, word):
    """Sum hidden states at each observation, independently of path enumeration."""
    labels = source["symbols"]
    weights = [Fraction(x) if y == word[0] else 0 for x, y in zip(source["initial"], labels)]
    columns = list(zip(*source["transition"]))
    for symbol in word[1:]:
        weights = [sum(x * Fraction(p) for x, p in zip(weights, column)) if y == symbol else 0
                   for y, column in zip(labels, columns)]
    return sum(weights)


class PredictionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.problem = json.loads((SKILL / "examples/problem.json").read_bytes())
        self.s = self.problem["system"]
        self.evidence = json.loads((SKILL / "examples/evidence.json").read_bytes())

    def replay(self, status="verified", runner=RUNNER):
        for name, data in (("problem", self.problem), ("evidence", self.evidence)):
            (self.root / name).write_text(json.dumps(data))
        proc = subprocess.run([sys.executable, "-IB", runner, SKILL.name, "problem", "evidence"],
                              cwd=self.root, text=True, capture_output=True, timeout=15)
        self.assertEqual(proc.returncode, {"verified": 0, "invalid": 2}.get(status, 1), proc)
        if status == "invalid":
            self.assertFalse(proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)
            return proc.stderr
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], status)
        checker = runner.parents[2] / SKILL.name / "scripts/check.py"
        self.assertEqual(report["checker_sha256"], sha256(checker.read_bytes()).hexdigest())
        return report["details"]

    def oracle(self):
        labels = sorted(set(self.s["symbols"]))
        result = {}
        for h in product(labels, repeat=self.s["history"]):
            p = forward(self.s, h)
            if p:
                result[h] = (p, {w: q / p for w in product(labels, repeat=self.s["horizon"])
                                 if (q := forward(self.s, h + w))})
        return result

    def check_laws(self, details, expected):
        seen = {}
        for group in details["groups"]:
            law = {tuple(x["word"]): Fraction(x["probability"]) for x in group["forecast"]}
            self.assertEqual(len(law), len(group["forecast"]))
            self.assertEqual(sum(law.values()), 1)
            self.assertTrue(group["histories"])
            for h, p in zip(group["histories"], group["history_probabilities"], strict=True):
                self.assertNotIn(tuple(h), seen)
                seen[tuple(h)] = (Fraction(p), law)
        self.assertEqual(seen, expected)
        count = len({frozenset(law.items()) for _, law in expected.values()})
        self.assertEqual(len(details["groups"]), count)
        self.assertEqual(details["classes"], count)
        witness = details["witness"]
        if count == 1:
            self.assertIsNone(witness)
        else:
            word = tuple(witness["continuation"])
            probabilities = [expected[tuple(h)][1].get(word, 0) for h in witness["histories"]]
            self.assertEqual(len(set(probabilities)), 2)
            self.assertEqual(witness["probabilities"], list(map(str, probabilities)))

    def test_example_and_resolved_labels(self):
        details = self.replay()
        self.assertEqual(details["witness"], dict(histories=[[0], [1]], continuation=[0],
                                                  probabilities=["0", "1/2"]))
        self.s["symbols"] = [0, 1, 2]
        self.assertEqual(self.replay("refuted")["classes"], 3)
        self.problem["claim"]["classes"] = 3
        self.check_laws(self.replay(), self.oracle())

    def test_forward_oracle_for_every_split_through_six(self):
        for symbols in ([0, 1, 1], [0, 1, 2]):
            for length in range(2, 7):
                for h in range(1, length):
                    with self.subTest(symbols=symbols, length=length, history=h):
                        self.s.update(symbols=symbols, history=h, horizon=length - h)
                        laws = self.oracle()
                        self.problem["claim"]["classes"] = len({frozenset(r.items()) for _, r in laws.values()})
                        self.check_laws(self.replay(), laws)

    def test_fair_independence_and_random_phase_alternation(self):
        fair = ["1/2", "1/2"]
        self.s.update(symbols=[0, 1], initial=fair, transition=[fair, fair], history=2, horizon=2)
        self.problem["claim"]["classes"] = 1
        self.check_laws(self.replay(), self.oracle())
        self.s["transition"] = [[0, 1], [1, 0]]
        result = self.replay("refuted")
        self.check_laws(result, self.oracle())
        self.assertEqual([g["histories"] for g in result["groups"]], [[[0, 1]], [[1, 0]]])
        self.s["initial"] = [1, 0]
        self.check_laws(self.replay(), self.oracle())

    def test_longer_horizon_splits_equal_one_step_forecasts(self):
        self.s.update(symbols=[0, 1, 0], initial=["1/3", "2/3", 0],
                      transition=[[1, 0, 0], [0, 0, 1], [0, 1, 0]])
        self.check_laws(self.replay("refuted"), self.oracle())
        self.s["horizon"] = 2
        self.check_laws(self.replay(), self.oracle())

    def test_difference_below_float_resolution(self):
        d = 10 ** 31
        edge = [f"{d // 2 + i}/{d}" for i in (-1, 1)]
        self.s.update(symbols=[0, 1], initial=["1/2", "1/2"], transition=[edge, edge[::-1]])
        self.check_laws(self.replay(), self.oracle())

    def test_path_limit_and_one_observed_label(self):
        self.s.update(symbols=[11] * 4, initial=["1/4"] * 4, transition=[["1/4"] * 4] * 4,
                      history=3, horizon=2)
        self.problem["claim"]["classes"] = 1
        result = self.replay()
        self.assertEqual(result["paths"], 1024)
        self.check_laws(result, self.oracle())

    def test_cap_and_invalid_neighbors(self):
        self.s.update(history=3, horizon=4)
        report = self.replay("unresolved")
        self.assertEqual((report["paths"], report["limit"]), (2187, 1024))
        self.assertNotIn("classes", report)
        for name, value in [("initial", [True, 0, 0]), ("initial", [0, 0, 0]), ("initial", [0] * 5),
                            ("initial", ["-1/2", "1/2", 1]), ("transition", [[1, 0]] * 3),
                            ("symbols", [0, False, 1]), ("history", 0), ("horizon", 9),
                            ("kind", "chain"), ("version", True)]:
            old = self.s[name]
            self.s[name] = value
            self.assertIn("system." + name, self.replay("invalid"))
            self.s[name] = old
        self.s["initial"][0] = 0.5
        self.assertIn("decimal", self.replay("invalid"))
        self.s["initial"][0] = "1/3"
        for path, obj in (("system", self.s), ("claim", self.problem["claim"])):
            obj["extra"] = 0
            self.assertIn(path, self.replay("invalid"))
            del obj["extra"]
        for count in (0, True, "1"):
            self.problem["claim"]["classes"] = count
            self.assertIn("claim.classes", self.replay("invalid"))
        self.problem["claim"]["classes"] = 2
        for evidence in ({}, {"recompute": 1}, {"recompute": True, "classes": 2}):
            self.evidence = evidence
            self.assertIn("evidence", self.replay("invalid"))

    def test_overwriting_hidden_paths_preserves_count_but_corrupts_law(self):
        script = self.root / SKILL.name / "scripts/check.py"
        script.parent.mkdir(parents=True)
        runner = self.root / "engineering-mode/scripts/science.py"
        runner.parent.mkdir(parents=True)
        runner.write_bytes(RUNNER.read_bytes())
        source = (SKILL / "scripts/check.py").read_text()
        script.write_text(source.replace(" += mass", " = mass"))
        mutant = self.replay(runner=runner)
        self.assertEqual(mutant["classes"], 2)
        self.assertNotEqual(mutant["witness"]["probabilities"], ["0", "1/2"])
        expected = self.oracle()
        with self.assertRaises(AssertionError):
            self.check_laws(mutant, expected)
        script.write_text(source.replace("range(len(initial))", "reversed(range(len(initial)))"))
        self.check_laws(self.replay(runner=runner), expected)
        self.check_laws(self.replay(), expected)


if __name__ == "__main__":
    unittest.main()
