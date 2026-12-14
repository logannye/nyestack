"""Replay rational port equations, singular cases and stock controls through the public CLI."""

from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
NAME = "compose-dynamical-systems"


def ports(rows):
    return dict(version=1, kind="linear", inputs=[1], stocks=[], delays=[], signals=rows, next=[], boundary=[0])


class Composition(unittest.TestCase):
    def setUp(self):
        examples = SKILLS / NAME / "examples"
        self.example = json.loads((examples / "problem.json").read_bytes())
        self.evidence = json.loads((examples / "evidence.json").read_bytes())

    def run_cli(self, query, expected="verified", *, skill=NAME, evidence=None):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "p").write_text(json.dumps(query))
            (path / "e").write_text(json.dumps(self.evidence if evidence is None else evidence))
            response = subprocess.run([sys.executable, "-IB", RUNNER, skill, "p", "e"], cwd=path,
                                      capture_output=True, text=True, timeout=15)
        self.assertEqual(response.returncode, {"verified": 0, "refuted": 1, "unresolved": 1, "invalid": 2}[expected],
                         response.stderr + response.stdout[:500])
        if expected == "invalid":
            self.assertFalse(response.stdout)
            self.assertNotIn("Traceback", response.stderr)
            return response.stderr
        result = json.loads(response.stdout)
        self.assertEqual(result["status"], expected)
        return result["checks"] if skill == "bundle" else result["details"]

    def test_every_two_port_matrix_against_minors_and_original_rows(self):
        systems = []
        for a, b, c, d in product((-1, 0, 1), repeat=4):
            # a*x + b*y = u, c*x + d*y = v. Compare all minors, including the augmented column.
            det = a * d - b * c
            rank = 2 if det else int(any((a, b, c, d)))
            for u, v in ((0, 0), (1, -1), (0, 1)):
                if det:
                    kind = "unique"
                elif a * v != c * u or b * v != d * u or (not rank and (u or v)):
                    kind = "inconsistent"
                else:
                    kind = "underdetermined"
                system = ports([[u, 1 - a, -b], [v, -c, 1 - d]])
                systems.append(((a, b, c, d, u, v, rank), dict(system=system, claim=dict(solution=kind))))
        for start in range(0, len(systems), 32):
            batch = systems[start:start + 32]
            checks = [dict(id=f"case-{j}", skill=NAME, problem=p) for j, (_, p) in enumerate(batch)]
            evidence = {c["id"]: self.evidence for c in checks}
            results = self.run_cli(dict(version=1, checks=checks), skill="bundle", evidence=evidence)
            self.assertEqual(set(results), set(evidence))
            for j, ((a, b, c, d, u, v, rank), problem) in enumerate(batch):
                result = results[f"case-{j}"]["details"]
                self.assertEqual(result["rank"], rank)
                self.assertEqual(result["solution"], problem["claim"]["solution"])
                if result["solution"] == "inconsistent":
                    x, y = map(Fraction, result["combination"])
                    self.assertEqual((x * a + y * c, x * b + y * d), (0, 0))
                    self.assertEqual(x * u + y * v, Fraction(result["contradiction"]))
                    self.assertNotEqual(x * u + y * v, 0)
                else:
                    x, y = map(Fraction, result["signals" if rank == 2 else "particular"])
                    self.assertEqual((a * x + b * y, c * x + d * y), (u, v))
                    if rank < 2:
                        p, q = map(Fraction, result["direction"])
                        self.assertNotEqual((p, q), (0, 0))
                        self.assertEqual((a * p + b * q, c * p + d * q), (0, 0))

    def test_delayed_queue_and_missing_source(self):
        info = self.run_cli(self.example)
        self.assertEqual((info["before"], info["after"], info["net"], info["residual"]), ("6", "7", "1", "0"))
        self.assertEqual((info["next"], info["delays"]), (["4"], ["3"]))
        system = self.example["system"]
        system["boundary"] = [0, -1]
        failed = self.run_cli(self.example, "refuted")
        self.assertEqual(failed["residual"], "3")
        self.assertEqual(failed["mismatches"], ["conserved"])
        self.example["claim"]["conserved"] = False
        self.run_cli(self.example)

    def test_an_internal_error_can_preserve_the_total(self):
        # Move admissions into the queue immediately and incorrectly retain the old delayed work.
        system = self.example["system"]
        system["signals"] = [[0, 0, 0, 1, 0]]
        system["next"] = [[1, -1, 1, 0, 0]]
        result = self.run_cli(self.example, "refuted")
        self.assertTrue(result["conserved"])
        self.assertEqual(set(result["mismatches"]), {"next", "delays"})
        self.assertEqual((result["next"], result["delays"]), (["6"], ["1"]))

    def test_parallel_delay_slots_and_a_tiny_unaccounted_inflow(self):
        system = dict(version=1, kind="linear", inputs=[2, 4], stocks=[1, 3],
                      delays=[dict(signal=1, value=5), dict(signal=0, value=7)],
                      signals=[[1, 0, 0, 0, 0, 0, 0, 0], [0, 1, 0, 0, 0, 0, 0, 0]],
                      next=[[0, 0, 1, 0, 1, 0, 0, 0], [0, 0, 0, 1, 0, 1, 0, 0]], boundary=[1, 1])
        claim = dict(solution="unique", conserved=True, signals=[2, 4], next=[6, 10], delays=[4, 2])
        query = dict(system=system, claim=claim)
        self.assertEqual(self.run_cli(query)["after"], "22")
        system["next"][0][0] = f"1/{2 * 10**30}"
        actual = self.run_cli(query, "refuted")
        self.assertEqual(actual["residual"], f"1/{10**30}")
        self.assertEqual(set(actual["mismatches"]), {"next", "conserved"})

    def test_tiny_nonzero_feedback_gap_and_singular_neighbor(self):
        den = 10**30
        problem = dict(system=ports([[1, f"{den-1}/{den}"]]), claim=dict(solution="unique", signals=[den]))
        self.assertEqual(self.run_cli(problem)["signals"], [str(den)])
        problem["system"]["signals"][0][1] = 1
        self.assertEqual(self.run_cli(problem, "refuted")["solution"], "inconsistent")
        problem["system"]["inputs"][0] = 0
        self.assertEqual(self.run_cli(problem, "refuted")["solution"], "underdetermined")

    def test_inserting_delay_replaces_instantaneous_feedback(self):
        system = ports([[1, 1]])
        self.run_cli(dict(system=system, claim=dict(solution="inconsistent")))
        system.update(delays=[dict(signal=0, value="1/2")], signals=[[1, 1, 0]], boundary=[1])
        claim = dict(solution="unique", conserved=True, signals=["3/2"], delays=["6/4"])
        self.run_cli(dict(system=system, claim=claim))
        system["delays"].clear()
        self.assertIn("signals[0]", self.run_cli(dict(system=system, claim=claim), "invalid"))

    def test_bit_limit_and_syntactic_validation_before_elimination(self):
        def chain(size):
            rows = [[0] * (size + 1) for _ in range(size)]
            for i, row in enumerate(rows):
                row[i] = 10**30
            return dict(system=ports(rows), claim=dict(solution="unique"))
        self.assertEqual(self.run_cli(chain(10))["signals"][-1], str(10**300))
        large = chain(11)
        self.assertIn("1024", self.run_cli(large, "unresolved")["reason"])
        large["claim"]["conserved"] = 1
        self.assertIn("claim.conserved", self.run_cli(large, "invalid"))

    def test_invalid_dimensions_labels_and_overrides(self):
        for name, value in (("version", True), ("kind", "chain"), ("inputs", [False, 2]),
                            ("stocks", ["1/0"]), ("delays", [dict(signal=1, value=3)]),
                            ("delays", [dict(signal=0)]), ("signals", []), ("signals", [[0, 0, 0]]),
                            ("boundary", []), ("next", []), ("next", [[1, 2, 3]])):
            with self.subTest(field=name):
                query = dict(self.example, system=dict(self.example["system"], **{name: value}))
                self.assertIn("system." + name, self.run_cli(query, "invalid"))
        for extra in (dict(solution="none"), dict(net=0), dict(signals=["1/0"]), dict(next=[]),
                      dict(delays=[False]), dict(solution="inconsistent", conserved=False)):
            query = dict(self.example, claim=dict(self.example["claim"], **extra))
            self.assertIn("claim", self.run_cli(query, "invalid"))
        for evidence in ({"recompute": 1}, {"recompute": True, "stocks": [0]}):
            self.assertIn("evidence", self.run_cli(self.example, "invalid", evidence=evidence))


if __name__ == "__main__":
    unittest.main()
