"""Check controller feasibility and nominal stability through the science CLI."""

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
NAME = "design-feedback-control"
EXAMPLES = SKILLS / NAME / "examples"


def example():
    return json.loads((EXAMPLES / "problem.json").read_bytes())


def synthesis(target, feasible=True):
    return {"mode": "synthesize", "target": target, "feasible": feasible}


class FeedbackTests(unittest.TestCase):
    def replay(self, problem, status="verified", evidence=None, skill=NAME):
        if evidence is None:
            evidence = json.loads((EXAMPLES / "evidence.json").read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            for path, value in (("input", problem), ("proof", evidence)):
                (Path(tmp) / path).write_text(json.dumps(value), encoding="utf-8")
            proc = subprocess.run([sys.executable, "-IB", RUNNER, skill, "input", "proof"],
                                  cwd=tmp, capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, {"invalid": 2, "verified": 0}.get(status, 1), proc)
        if status == "invalid":
            self.assertTrue(proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertEqual(proc.stdout, "")
            return
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], status, report)
        if skill == "bundle":
            return report["checks"]
        if status != "verified":
            self.assertTrue(report["details"]["reason"])
        return report["details"]

    def test_construct_then_freeze_gain(self):
        p = example()
        self.assertEqual(self.replay(p)["characteristic"], ["1", "-1/2"])
        p["system"]["K"] = [["5/4"]]
        wrong = self.replay(p, "refuted")
        self.assertTrue(wrong["stable"])
        self.assertFalse(wrong["matches_target"])
        d = dict(p, claim=synthesis([["1/2"]]))
        gain = self.replay(d)["gain"]
        self.assertEqual(gain, [["1"]])
        self.replay(dict(p, claim=synthesis([["1/2"]], False)), "refuted")
        p["system"]["K"] = gain
        self.replay(p)
        p["system"]["K"] = [[0]]
        self.replay(dict(p, claim=synthesis([["3/2"]])))
        p["claim"]["target"] = [["3/2"]]
        self.assertFalse(self.replay(p, "refuted")["stable"])

    def test_rectangular_plant_partial_output_and_transient(self):
        # Row i of the correction must be K_i times the observed row for i < 2.
        p = example()
        p["system"].update(A=[[2, 5, -2], [-1, -2, "5/4"], [3, 6, -3]],
                           B=[[1, 0], [0, 1], [1, -1]], C=[[1, 2, -1]], K=[[0], [0]],
                           state=[1]*3, action=[1]*2, disturbance=[0]*3)
        target = [[0, 1, 0], [0, 0, "1/4"], [0, 0, 0]]
        gain = self.replay(dict(p, claim=synthesis(target)))["gain"]
        self.assertEqual(gain, [["2"], ["-1"]])
        p["system"]["K"] = gain
        p["claim"]["target"] = target
        self.assertEqual(self.replay(p)["characteristic"], ["1", "0", "0", "0"])

    def test_nonunique_gain_and_independent_readback_of_impossibility(self):
        p = example()
        p["system"].update(B=[[0, 2]], C=[[1], [2]], K=[[0, 0], [0, 0]], action=[1, 1], noise=[0, 0])
        k = self.replay(dict(p, claim=synthesis([[0]])))["gain"]
        self.assertEqual(2*Fraction(k[1][0]) + 4*Fraction(k[1][1]), Fraction(3, 2))
        p["system"].update(A=[[1, 1], [1, 2]], B=[[1], [1]], C=[[1, 1]], K=[[0]],
                           state=[1, 1], noise=[0], action=[1], disturbance=[0, 0])
        target = [[0, 0], [0, 0]]
        bad = self.replay(dict(p, claim=synthesis(target)), "refuted")
        weights = list(map(Fraction, bad["weights"]))
        self.assertEqual(sum(weights), 0)
        self.assertNotEqual(weights[3], 0)
        self.assertEqual(weights[3], Fraction(bad["residual"]))
        self.replay(dict(p, claim=synthesis(target, False)))

    def test_delay_loses_strict_decay(self):
        p = example()
        p["system"]["delay"] = 1
        self.replay(p, "invalid")
        p["claim"]["target"] = [["3/2", -1], [1, 0]]
        marginal = self.replay(p, "refuted")
        self.assertEqual(marginal["characteristic"], ["1", "-3/2", "1"])
        self.assertEqual(marginal["failed_degree"], 2)
        p["system"].update(A=[[1]], K=[["1/4"]])
        p["claim"]["target"] = [[1, "-1/4"], [1, 0]]
        self.replay(p)

    def test_unit_circle_and_nearby_rationals(self):
        for sign in ("", "-"):
            for value, expected in (("9999999/10000000", True), ("1", False), ("10000001/10000000", False)):
                p = example()
                p["system"].update(A=[[sign + value]], K=[[0]])
                p["claim"]["target"] = [[sign + value]]
                d = self.replay(p, "verified" if expected else "refuted")
                self.assertEqual(d["stable"], expected)

    def test_quadratics_against_three_independent_inequalities(self):
        entries, evidence, expected = [], {}, {}
        for i, (a, k) in enumerate(product(range(-2, 3), range(-2, 3))):
            p = example()
            p["system"].update(A=[[str(a)]], K=[[str(Fraction(k, 2))]], delay=1)
            p["claim"]["target"] = [[a, str(-Fraction(k, 2))], [1, 0]]
            key = "case-" + str(i)
            entries.append(dict(id=key, skill=NAME, problem=p))
            evidence[key] = {"recompute": True}
            expected[key] = 2 - 2*a + k > 0 and 2 + 2*a + k > 0 and 2 - k > 0
        checks = self.replay(dict(version=1, checks=entries), "refuted", evidence, "bundle")
        self.assertEqual({k: r["details"]["stable"] for k, r in checks.items()}, expected)

    def test_hidden_growth_in_a_coupled_map_with_small_determinant(self):
        # The leading block has roots ±i/2. The other roots are 1/4 and a hidden scalar.
        p = example()
        p["system"].update(B=[[1], [0], [0], [0]], C=[[1, 0, 0, 0]], K=[[0]],
                           state=[1]*4, noise=[0], action=[1], disturbance=[0]*4)
        for value, status in (("1/2", "verified"), ("3/2", "refuted")):
            f = [[0, "-1/2", 1, 0], ["1/2", 0, 0, 0],
                 [0, 0, "1/4", 0], [0, 0, 0, value]]
            p["system"]["A"] = f
            p["claim"]["target"] = f
            coeff = list(map(Fraction, self.replay(p, status)["characteristic"]))
            # Compare det(zI−F) at five points to fix the degree-four polynomial.
            for z in range(5):
                expected = (z*z + Fraction(1, 4)) * (z - Fraction(1, 4)) * (z - Fraction(value))
                self.assertEqual(sum(c * z**(4-i) for i, c in enumerate(coeff)), expected)

    def test_maximum_delay_state_and_free_modes(self):
        p = example()
        unit = [[int(i == j) for j in range(6)] for i in range(6)]
        zero = [[0]*6 for _ in range(6)]
        p["system"].update(A=zero, B=unit, C=unit, K=zero, delay=1,
                           state=[1]*6, action=[1]*6, noise=[0]*6, disturbance=[0]*6)
        p["claim"]["target"] = [[0]*12 for _ in range(6)] + [row + [0]*6 for row in unit]
        self.assertEqual(self.replay(p)["characteristic"], ["1"] + ["0"]*12)
        p["system"]["delay"] = 0
        self.assertEqual(self.replay(dict(p, claim=synthesis(unit)))["gain"],
                         [[str(-v) for v in row] for row in unit])

    def test_strict_claim_and_certificate(self):
        p = example()
        for claim in (False, {}, {"mode": "check"}, synthesis([[0]], 0),
                      {"mode": "verify", "target": [[True]]}, {"mode": "verify", "target": [[0]], "K": [[1]]}):
            self.replay(dict(p, claim=claim), "invalid")
        for e in ({}, {"recompute": 1}, {"recompute": False}, {"recompute": True, "K": [[1]]}):
            self.replay(p, "invalid", e)
        p["system"]["delay"] = 1
        self.replay(dict(p, claim=synthesis([[1]])), "invalid")


if __name__ == "__main__":
    unittest.main()
