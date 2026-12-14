"""Check the identification CLI with exact rivals, probes and independent rank witnesses."""

from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
NAME = "identify-system-dynamics"


class Identification(unittest.TestCase):
    def setUp(self):
        examples = SKILLS / NAME / "examples"
        self.problem = json.loads((examples / "problem.json").read_bytes())
        self.system, self.claim = self.problem["system"], self.problem["claim"]
        self.evidence = json.loads((examples / "evidence.json").read_bytes())

    def replay(self, status="verified"):
        return self.invoke(NAME, self.problem, self.evidence, status)

    def invoke(self, skill, problem, evidence, status):
        with tempfile.TemporaryDirectory() as directory:
            for name, data in (("p", problem), ("e", evidence)):
                (Path(directory) / name).write_text(json.dumps(data))
            run = subprocess.run([sys.executable, "-IB", RUNNER, skill, "p", "e"], cwd=directory,
                                 capture_output=True, text=True, timeout=15)
        if status == "invalid":
            self.assertEqual(run.returncode, 2, run)
            self.assertNotIn("Traceback", run.stderr)
            self.assertFalse(run.stdout)
            return run.stderr
        self.assertEqual(run.returncode, int(status != "verified"), run)
        result = json.loads(run.stdout)
        self.assertEqual(result["status"], status, result)
        return result["checks"] if skill == "bundle" else result["details"]

    def test_scalar_pairs_against_determinants(self):
        # Fix one scalar plant x' = u. Each bundle varies the second calibration record.
        self.system["A"] = [[0]]
        rows = list(product((-1, 0, 1), repeat=3))
        for first in rows:
            checks = []
            for index, last in enumerate(rows):
                samples = [dict(x=[x], u=[u], next=[t]) for x, u, t in (first, last)]
                claim = dict(self.claim, samples=samples)
                checks.append(dict(id=f"row{index}", skill=NAME, problem=dict(self.problem, claim=claim)))
            proof = {case["id"]: self.evidence for case in checks}
            answers = self.invoke("bundle", dict(version=1, checks=checks), proof, "refuted")
            for index, last in enumerate(rows):
                data = answers[f"row{index}"]
                info = data["details"]
                determinant = first[0] * last[1] - first[1] * last[0]
                rank = 2 if determinant else int(any(first[:2] + last[:2]))
                self.assertEqual(info["data_rank"], rank)
                named = all(u == t for _, u, t in (first, last))
                expected = "verified" if named and rank == 2 else "refuted"
                self.assertEqual(data["status"], expected)
                if info["fit"] == "inconsistent":
                    sums = [sum(Q(term["weight"]) * (first, last)[term["sample"]][j]
                                for term in info["conflict"]) for j in range(3)]
                    self.assertEqual(sums[:2], [0, 0])
                    self.assertNotEqual(sums[2], 0)
                else:
                    a, b = map(Q, info["particular_A_B"][0])
                    for x, u, target in (first, last):
                        self.assertEqual(a * x + b * u, target)
                    self.assertEqual(info["fit"] == "excluded", not named)

    def test_feedback_hides_the_open_loop(self):
        exact = self.replay()
        self.assertEqual(exact["particular_A_B"], [["3/2", "1"]])
        self.claim["samples"][1] = {"x": [2], "u": [-2], "next": [1]}
        wrong = self.replay("refuted")
        self.assertEqual((wrong["fit"], wrong["data_rank"]), ("ambiguous", 1))
        self.claim["fit"] = "ambiguous"
        data = self.replay()
        a, b = map(Q, data["alternative_A_B"][0])
        self.assertEqual(a - b, Q(1, 2))
        self.assertNotEqual((a, b), (Q(3, 2), Q(1)))
        probe = data["probe"]
        x, u = Q(probe["x"][0]), Q(probe["u"][0])
        self.assertTrue(abs(x) <= 2 and abs(u) <= 3)
        predicted, rival = Q(3, 2) * x + u, a * x + b * u
        self.assertNotEqual(predicted, rival)
        self.assertEqual(Q(probe["named_next"][0]), predicted)
        self.assertEqual(Q(probe["alternative_next"][0]), rival)
        self.assertLessEqual(max(abs(predicted), abs(rival)), 2)
        self.claim["samples"].append({"x": probe["x"], "u": probe["u"], "next": probe["named_next"]})
        self.claim["fit"] = "unique"
        self.replay()

    def test_bad_candidate_differs_from_impossible_data(self):
        self.system["A"] = [[1]]
        wrong = self.replay("refuted")
        self.assertEqual((wrong["fit"], wrong["sample"]), ("excluded", 0))
        self.assertEqual(wrong["particular_A_B"], [["3/2", "1"]])
        self.claim["samples"].append({"x": [1], "u": [0], "next": [1]})
        data = self.replay("refuted")
        self.assertEqual(data["fit"], "inconsistent")
        for key in ("x", "u", "next"):
            total = sum(Q(term["weight"]) * Q(self.claim["samples"][term["sample"]][key][0])
                        for term in data["conflict"])
            self.assertEqual(total != 0, key == "next")
        self.claim["samples"] = [dict(x=[0], u=[0], next=[1])]
        self.assertEqual(self.replay("refuted")["conflict"], [dict(sample=0, weight="1")])

    def test_left_and_right_null_spaces_are_distinct(self):
        self.system.update(A=[[1, 1], [0, 1]], B=[[1], [0]], C=[[0, 1]],
                           state=[2, 2], disturbance=[0, 0])
        self.claim.update(observable=False, reachable=False, samples=[
            {"x": [0, 0], "u": [1], "next": [1, 0]},
            {"x": [0, 1], "u": [0], "next": [1, 1]},
            {"x": [1, 0], "u": [0], "next": [1, 0]}])
        data = self.replay()
        self.assertEqual(data["data_rank"], 3)
        self.assertEqual(data["unobservable_basis"], [["1", "0"]])
        self.assertEqual(data["unreachable_normals"], [["0", "1"]])
        self.system.update(C=[[1, 0]], B=[[0], [1]])
        self.claim["samples"][0]["next"] = [0, 1]
        self.replay("refuted")
        self.claim.update(observable=True, reachable=True)
        data = self.replay()
        self.assertEqual((data["reachability_rank"], data["observability_rank"]), (2, 2))

    def test_locked_input_keeps_a_structural_rank_but_allows_no_probe(self):
        self.system["action"] = [0]
        self.claim.update(fit="ambiguous", samples=[{"x": [1], "u": [0], "next": ["3/2"]}])
        result = self.replay()
        self.assertIsNone(result["probe"])
        self.assertEqual(result["reachability_rank"], 1)

    def test_small_nonzero_pivot_and_permutation(self):
        self.claim["samples"][1] = {"x": [0], "u": ["1/10000000"], "next": ["1/10000000"]}
        self.claim["samples"].reverse()
        self.assertEqual(self.replay()["particular_A_B"], [["3/2", "1"]])

    def test_no_vacuous_or_silently_replaced_rows(self):
        for samples in ([], self.claim["samples"] * 65,
                        [dict(x=[1], u=[4], next=[0])], [dict(x=[1], u=[0], next=[True])]):
            self.claim["samples"], previous = samples, self.claim["samples"]
            self.assertIn("samples", self.replay("invalid"))
            self.claim["samples"] = previous
        self.claim["reachable"] = 1
        self.assertIn("reachable", self.replay("invalid"))
        self.claim["reachable"] = True
        self.evidence["recompute"] = 1
        self.assertIn("recompute", self.replay("invalid"))
        self.evidence.update(recompute=True, samples=[])
        self.assertIn("evidence", self.replay("invalid"))


if __name__ == "__main__":
    unittest.main()
