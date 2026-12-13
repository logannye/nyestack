"""Check the public commands across the repository and both installed skill trees."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
TOOLS = {"flow": "control-renormalization-flows", "limit": "establish-continuum-limits",
         "geometry": "test-emergent-geometry"}


class PhysicsLimits(unittest.TestCase):
    def launch(self, script, *args, data=None, code=0):
        p = subprocess.run([sys.executable, "-IB", script, *args], input=data,
                           capture_output=True, timeout=30)
        self.assertEqual(p.returncode, code, (script, p.stdout, p.stderr))
        if code:
            self.assertFalse(p.stdout)
            self.assertIn(b"duplicate", p.stderr.lower())
            self.assertIn(b"example.json", p.stderr)
            self.assertNotIn(b"Traceback", p.stderr)
            return
        return json.loads(p.stdout)

    def test_public_examples_and_recovery(self):
        results = {}
        for tag, name in TOOLS.items():
            root = SKILLS / name
            p = root / "examples/example.json"
            script = root / "scripts" / (tag + ".py")
            out = self.launch(script, p)
            self.assertEqual(out["input_sha256"], sha256(p.read_bytes()).hexdigest())
            self.launch(script, "-", data=b'{"x":0, "x":1}', code=2)
            self.assertEqual(self.launch(script, "-", data=p.read_bytes()), out)
            results[tag] = out
        f = results["flow"]
        self.assertEqual((f["result"], f["q"], f["defect_norm"], f["distance_limsup_bound"]),
                         ("certified", "1/4", "1/16", "1/12"))
        self.assertEqual(results["limit"]["common_box"], {"x": ["47/192", "55/192"]})
        g = results["geometry"]
        self.assertEqual(g["missing"], [{"pair": ["A", "C"], "lower": "0", "lower_attained": False,
                                         "upper": "2", "forced": False}])
        self.assertTrue(g["jointly_compatible"])

    def test_same_two_readings_do_not_identify_the_limit(self):
        out = self.launch(SKILLS / TOOLS["limit"] / "scripts/three_states.py")
        self.assertEqual(out["scope"], "diagonal_three_state_example")
        self.assertEqual(out["gain"], "1/4")
        self.assertEqual(out["orbit"], ["0", "1/4", "17/64", "4385/16384"])
        early, late = out["through_level_2"], out["through_level_3"]
        self.assertEqual(early["result"], "inconclusive")
        self.assertEqual(early["common_box"], {"AC": ["143/192", "145/192"]})
        self.assertEqual(late["result"], "disjoint_limits")
        self.assertEqual(late["conflict"], {"observable": "AC", "left": "minus", "right": "plus",
                                            "upper": "36253/49152", "lower": "37475/49152"})
        x, radius = Q(4385, 16384), Q(1, 192)
        for name, ac in [("plus", Q(1, 2) + x), ("minus", 1 - x)]:
            metric = out["metrics_at_level_3"][name]
            self.assertEqual(metric["result"], "ambiguous")
            self.assertEqual(metric["missing"], [{"pair": ["A", "C"], "lower": "0", "lower_attained": False,
                                                  "upper": "1", "forced": False}])
            self.assertEqual(metric["diagnostics"], [{"pair": ["A", "C"], "value": str(ac),
                                                      "status": "compatible"}])
            row, = [b for b in late["branches"] if b["id"] == name]
            self.assertEqual(row["last_tail"]["AC"], str(radius))
            self.assertEqual(row["limit_box"]["AC"], [str(ac - radius), str(ac + radius)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills", type=Path, default=SKILLS, help="Installed skills directory")
    SKILLS = parser.parse_args().skills
    unittest.main(argv=[sys.argv[0]])
