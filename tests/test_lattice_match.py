"""Check joint lattice matching with exhaustive reference paths on small graphs."""
import copy
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/calibrate-lattice-models"
TOOL = SKILL / "scripts/match.py"
EXAMPLE = SKILL / "examples/example.json"


class Matching(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(EXAMPLE.read_text())
        self.rows = self.doc["levels"][1]["rows"]

    def run_tool(self, data=None, fail=None):
        if data is None:
            data = self.doc
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        p = subprocess.run([sys.executable, "-IB", TOOL, "-"], input=raw, capture_output=True, timeout=10)
        if fail:
            self.assertEqual(p.returncode, 2)
            self.assertFalse(p.stdout)
            self.assertIn(fail, p.stderr.decode())
            self.assertNotIn(b"Traceback", p.stderr)
            return
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_joint_matching_and_explicit_scheme(self):
        answer = self.run_tool()
        self.assertEqual(answer["result"], "excluded")
        self.assertEqual(answer["first_blocked_level"], {"certain": 1, "possible": 1})
        self.assertIsNone(answer["selected"])
        self.assertFalse(answer["levels"][1]["rows"]["D"]["scheme_matches"])
        self.rows[0]["values"]["speed"] = ["9/10", "11/10"]
        answer = self.run_tool()
        self.assertEqual(answer["selected"], ["A", "B"])
        self.assertEqual(answer["result"], "matched")
        self.assertEqual(answer["checks_on_selected"]["response"], ["inside", "inside"])

    def test_checks_do_not_select_and_weak_readings_stay_open(self):
        self.rows[0]["values"]["speed"] = [1, 1]
        self.rows[1]["values"]["mass"] = ["1/2", "1/2"]
        self.rows[0]["values"]["response"] = [8, 9]
        data = self.run_tool()
        self.assertEqual(data["selected"], ["A", "B"])
        self.assertEqual(data["checks_on_selected"]["response"], ["inside", "outside"])
        self.rows.reverse()
        self.assertEqual(self.run_tool()["selected"], data["selected"])
        self.rows[-1]["parents"] = []
        self.rows[1]["values"]["mass"] = ["1/2", 1]
        for reading in (["1/2", 1], None):
            self.rows[1]["values"]["mass"] = reading
            data = self.run_tool()
            self.assertEqual(data["result"], "inconclusive")
            self.assertEqual(data["unresolved_path"], ["A", "C"])
            self.assertIsNone(data["first_blocked_level"]["possible"])
            self.assertEqual(data["first_blocked_level"]["certain"], 1)

    def test_negative_dimension_and_boundary(self):
        self.doc["targets"]["response"].update(dimension=-1, window=["1/4", 1])
        self.rows[0]["values"]["speed"] = [1, 1]
        a = self.run_tool()
        self.assertEqual(a["checks_on_selected"]["response"], ["inside", "inside"])
        self.assertEqual(a["levels"][1]["rows"]["B"]["measurements"]["response"]["physical"], ["1/4"]*2)

    def test_compare_path_enumeration(self):
        rng = random.Random(1761)
        for trial in range(24):
            table = []
            rows = []
            for i in range(4):
                previous = rows
                rows = []
                for j in range(3):
                    parents = [r["id"] for r in previous if rng.randrange(4)]
                    value = rng.choice([[1, 1], [1, 1], [0, 2], [3, 3], None])
                    rows.append(dict(id=f"s{i}r{j}", scheme="a", parents=parents,
                                     bare={"g": j}, values={"x": value}))
                rng.shuffle(rows)
                table.append({"a": 5-i, "rows": rows})
            doc = dict(scheme="a", targets={"x": dict(role="fit", window=[1, 1], dimension=0)}, levels=table)
            whole = [chain for chain in product(*(t["rows"] for t in table))
                     if all(x["id"] in y["parents"] for x, y in zip(chain, chain[1:]))]
            certain = sorted([r["id"] for r in path] for path in whole
                             if all(r["values"]["x"] == [1, 1] for r in path))
            possible = sorted([r["id"] for r in path] for path in whole
                              if all(r["values"]["x"] != [3, 3] for r in path))
            observed = self.run_tool(doc)
            with self.subTest(trial=trial):
                self.assertEqual(observed["selected"], certain[0] if certain else None)
                self.assertEqual(observed["unresolved_path"], possible[0] if possible and not certain else None)
                self.assertEqual(observed["result"], "matched" if certain else "inconclusive" if possible else "excluded")

    def test_step_order_and_peak_budget(self):
        flow = self.run_tool()["flow"]
        self.assertEqual(flow["result"], "inconclusive")
        self.assertEqual(flow["first_uncovered_level"], 1)
        extra = copy.deepcopy(self.doc["levels"][0])
        extra["a"] = "1/8"
        extra["rows"][0].update(id="E", parents=["B"])
        self.doc["levels"].append(extra)
        self.doc["flow"]["steps"].append(["1/3", "1/200"])
        flow = self.run_tool()["flow"]
        self.assertEqual(Fraction(flow["bounds"][-1]), Fraction(1, 100)*2/3+Fraction(1, 100)/3+Fraction(1, 200))
        self.assertEqual(flow["result"], "inconclusive")
        self.doc["flow"]["budget"] = "3/100"
        self.assertEqual(self.run_tool()["flow"]["result"], "sufficient")

    def test_invalid_inputs(self):
        for bad, field in ((b'{"a":2,"a":3}', "duplicate"), (b"{", "JSON"), (b"\xff", "JSON"),
                           (b" "*131073, "too large"), (b"["*2000, "JSON")):
            self.run_tool(bad, fail=field)
        for patch, field in (({"id": "A"}, ".id"), ({"parents": ["B"]}, ".parents"),
                             ({"parents": ["A", "A"]}, ".parents"), ({"bare": {"x": True}}, ".bare.x"),
                             ({"values": {}}, ".values"), ({"extra": None}, "fields")):
            data = copy.deepcopy(self.doc)
            data["levels"][1]["rows"][0].update(patch)
            self.run_tool(data, fail=field)
        for value in (False, -1, 0, "1/0", "1/2", "1", 0.125, float("inf"), None):
            self.doc["levels"][1]["a"] = value
            self.run_tool(fail="levels[1].a")
        self.doc["levels"][1]["a"] = "1/4"
        self.doc["flow"]["steps"] = [[-1, 0]]
        self.run_tool(fail="flow.steps[0]")


if __name__ == "__main__":
    unittest.main()
