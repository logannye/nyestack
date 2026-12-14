"""Compare interval claims to independent evaluations of the plant and sensor at every corner."""

from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
NAME = "verify-robust-control"


def corners(limits):
    return product(*[(-Q(limit), Q(limit)) for limit in limits])


def step(s, plant, x, old, v, w):
    def dot(row, values):
        return sum(Q(r) * z for r, z in zip(row, values, strict=True))

    seen = [dot(row, old if s["delay"] else x) + e for row, e in zip(s["C"], v, strict=True)]
    command = [-dot(row, seen) for row in s["K"]]
    nxt = [dot(a, x) + dot(b, command) + e
           for a, b, e in zip(plant["A"], plant["B"], w, strict=True)]
    return command, nxt


class RobustTests(unittest.TestCase):
    def setUp(self):
        self.problem = json.loads((SKILLS / NAME / "examples/problem.json").read_text())
        self.system = self.problem["system"]
        self.claim = self.problem["claim"]

    def replay(self, expected="verified", recompute=True):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "plant").write_text(json.dumps(self.problem))
            (root / "proof").write_text(json.dumps(dict(recompute=recompute)))
            p = subprocess.run([sys.executable, "-IB", SKILLS / "engineering-mode/scripts/science.py",
                                NAME, "plant", "proof"], cwd=tmp, capture_output=True, timeout=10)
        if expected == "invalid":
            self.assertEqual((p.returncode, p.stdout), (2, b""))
            self.assertNotIn(b"Traceback", p.stderr)
            return p.stderr.decode()
        self.assertEqual(p.returncode, int(expected != "verified"), p.stderr)
        result = json.loads(p.stdout)
        self.assertEqual(result["status"], expected, result)
        return result["details"]

    def check_witness(self, row):
        s = self.system
        plant = [s, *self.claim["vertices"]][row["vertex"]]
        x, old, v, w = [list(map(Q, row.get(k, []))) for k in ("x", "previous", "v", "w")]
        for key, vals in (("state", x), ("noise", v), ("disturbance", w), ("state", old or x)):
            self.assertTrue(all(abs(z) <= Q(lim) for z, lim in zip(vals, s[key], strict=True)))
        command, nxt = step(s, plant, x, old, v, w)
        self.assertEqual(list(map(Q, row["command"])), command)
        self.assertEqual(list(map(Q, row["next"])), nxt)
        values = command if row["bound"] == "action" else nxt
        i = row["component"]
        self.assertEqual(abs(values[i]), Q(row["peak"]))
        self.assertGreater(abs(values[i]), Q(s[row["bound"]][i]))

    def test_switching_vertex_and_command_threshold(self):
        self.system["action"] = ["17/8"]
        self.claim["vertices"][0]["A"] = [["29/16"]]
        self.assertEqual(self.replay()["state_max"], ["2"])
        self.claim["vertices"][0]["A"] = [["29/16", 1]]
        self.assertIn("vertices", self.replay("invalid"))
        self.claim["vertices"][0]["A"] = [["1812501/1000000"]]
        row = self.replay("refuted")["violation"]
        self.assertEqual((row["vertex"], row["bound"]), (1, "state"))
        self.check_witness(row)
        self.claim.update(vertices=[], invariant=False)
        self.assertTrue(self.replay("refuted")["invariant"])
        self.system["action"] = [2]
        bad = self.replay()["violation"]
        self.assertEqual(bad["bound"], "action")
        self.check_witness(bad)

    def test_delay_breaks_cancellation(self):
        self.system.update(A=[[1]], noise=[0], disturbance=[0])
        self.claim["vertices"] = []
        self.assertEqual(self.replay()["state_max"], ["0"])
        self.system["delay"] = 1
        row = self.replay("refuted")["violation"]
        self.assertEqual(row["peak"], "4")
        self.check_witness(row)

    def test_all_corners_of_mixed_sign_rectangular_plants(self):
        s = self.system
        s.update(A=[[1, "1/2"], [-1, 0]], B=[[1], [-2]], C=[[1, 1], [1, -1]],
                 K=[["1/2", -1]], state=[1, 2], noise=["1/4", "1/8"], disturbance=["1/2", 1])
        self.claim["vertices"] = [dict(A=[[2, 1], [0, 0]], B=[[-1], [1]])]
        for delay, limit in product((0, 1), (1, 20)):
            s.update(delay=delay, action=[limit])
            details = self.replay("refuted")
            for i, plant in enumerate([s, *self.claim["vertices"]]):
                trials = [step(s, plant, x, y, v, w)
                          for x, y, v, w in product(corners(s["state"]), corners(s["state"]),
                                                    corners(s["noise"]), corners(s["disturbance"]))]
                self.assertEqual(max(abs(u[0]) for u, _ in trials), Q(details["action_max"][0]))
                for j in range(2):
                    self.assertEqual(max(abs(z[j]) for _, z in trials),
                                     Q(details["state_by_vertex"][i][j]))
            self.check_witness(details["violation"])

    def test_reject_unspecified_dynamics_and_wrong_evidence(self):
        self.assertIn("recompute", self.replay("invalid", 1))
        self.claim.update(invariant=0)
        self.assertIn("invariant", self.replay("invalid"))
        self.claim.update(invariant=True, vertices=[{"A": [[0]], "B": [[1]], "C": [[0]]}])
        self.assertIn("vertices", self.replay("invalid"))
        self.claim.update(vertices=[{"A": [[1]], "B": [[1]]}] * 16)
        self.assertIn("vertices", self.replay("invalid"))


if __name__ == "__main__":
    unittest.main()
