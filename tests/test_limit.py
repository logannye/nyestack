"""Compare the public continuum checker with pairwise constraints and explicit geometric sums."""
import copy
from fractions import Fraction
import hashlib
from itertools import combinations
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/establish-continuum-limits"
TOOL = SKILL / "scripts/limit.py"
EXAMPLE = SKILL / "examples/example.json"


def pairwise_reference(rows, amplitude, ratio):
    intervals = []
    for row in rows:
        value = Fraction(row["values"]["x"])
        error = Fraction(row["errors"]["x"])
        intervals.append((row["n"], value - error, value + error))
    steps = [amplitude * ratio**n for n in range(intervals[-1][0])]
    for (n, a, b), (m, c, d) in combinations(intervals, 2):
        if max(a - d, c - b) > sum(steps[n:m]):
            return None
    radii = [amplitude / (1 - ratio) - sum(steps[:n]) for n, _, _ in intervals]
    return [str(max(a - t for (_, a, _), t in zip(intervals, radii))),
            str(min(b + t for (_, _, b), t in zip(intervals, radii)))]


class LimitTest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(EXAMPLE.read_bytes())
        self.branch = self.doc["branches"][0]
        self.law = self.doc["increments"]

    def run_tool(self, data=None, fail=None):
        data = self.doc if data is None else data
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        p = subprocess.run([sys.executable, "-IB", TOOL, "-"], input=raw, capture_output=True, timeout=10)
        if fail:
            self.assertEqual(p.returncode, 2, p)
            self.assertFalse(p.stdout)
            self.assertNotIn(b"Traceback", p.stderr)
            self.assertIn(fail, p.stderr.decode())
            self.assertIn(b"examples/example.json", p.stderr)
            return
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(p.stderr)
        result = json.loads(p.stdout)
        self.assertEqual(result["input_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["family"], self.doc["family"])
        return result

    def test_file_and_stream_example(self):
        p = subprocess.run([sys.executable, "-IB", "scripts/limit.py", "examples/example.json"],
                           cwd=SKILL, capture_output=True, check=True, timeout=10)
        data = self.run_tool(EXAMPLE.read_bytes())
        self.assertEqual(data, json.loads(p.stdout))
        self.assertEqual(data["result"], "conditional_cauchy")
        self.assertEqual(data["scope"], "conditional_on_shared_increment_bound_and_samples")
        self.assertEqual(data["common_box"], {"x": ["47/192", "55/192"]})
        self.assertEqual(data["branches"], [{"id": "orbit", "last_n": 2, "last_tail": {"x": "1/48"},
                                            "limit_box": data["common_box"]}])

    def test_finite_only_does_not_infer_a_rate(self):
        del self.doc["increments"]
        self.branch["samples"][-1]["values"]["x"] = 5000
        answer = self.run_tool()
        self.assertEqual(answer["result"], "inconclusive")
        self.assertEqual(answer["scope"], "finite_samples_only")
        self.assertEqual(answer["reason"], "missing_increment_bound")
        self.assertNotIn("common_box", answer)

    def test_older_constraint_skipped_levels_and_saturation(self):
        self.law.update(A={"x": 1}, r="1/2")
        middle = {"n": 1, "values": {"x": 2}, "errors": {"x": 2}}
        last = {"n": 2, "values": {"x": "150000000001/100000000000"}}
        for extra in ([], [middle]):
            with self.subTest(extra=extra):
                self.branch["samples"] = [{"n": 0, "values": {"x": 0}}, *extra, last]
                last["values"]["x"] = "150000000001/100000000000"
                answer = self.run_tool()
                self.assertEqual(answer["result"], "inconsistent_samples")
                self.assertEqual(answer["conflict"]["n"], 2)
                self.assertEqual(answer["conflict"]["allowed"][1], "3/2")
                self.assertNotIn("common_box", answer)
                last["values"]["x"] = "3/2"
                self.assertEqual(self.run_tool()["common_box"]["x"], ["1", "2"])
                last["errors"] = {"x": "1/8"}
                last["values"]["x"] = "13/8"
                self.assertEqual(self.run_tool()["common_box"]["x"], ["1", "2"])
                del last["errors"]

    def test_disjoint_touching_and_equal_branches(self):
        self.law.update(A={"x": 1}, r=0)
        self.branch["samples"] = [{"n": 0, "values": {"x": 0}}]
        other = {"id": "other", "samples": [{"n": 0, "values": {"x": 3}}]}
        self.doc["branches"].append(other)
        answer = self.run_tool()
        self.assertEqual(answer["result"], "disjoint_limits")
        self.assertEqual(answer["conflict"], {"observable": "x", "left": "orbit", "right": "other",
                                              "upper": "1", "lower": "2"})
        other["samples"][0]["values"]["x"] = 2
        answer = self.run_tool()
        self.assertEqual(answer["common_box"]["x"], ["1", "1"])
        self.assertEqual(answer["result"], "inconclusive")
        for branch in self.doc["branches"]:
            branch["samples"].append({"n": 3, "values": {"x": 1}})
        self.assertEqual(self.run_tool()["result"], "conditional_same_limit")
        other["samples"].append({"n": 4, "values": {"x": 0}})
        self.assertEqual(self.run_tool()["result"], "inconsistent_samples")

    def test_shared_components_and_nonzero_errors(self):
        self.doc["observables"] = ["x", "y"]
        self.law["A"]["y"] = 0
        for row in self.branch["samples"]:
            row["values"]["y"] = -1
            row["errors"] = {"x": 0, "y": "1/2"}
        second = copy.deepcopy(self.branch)
        second["id"] = "second"
        self.doc["branches"].append(second)
        answer = self.run_tool()
        self.assertEqual(answer["result"], "inconclusive")
        self.assertEqual(answer["reason"], "overlapping_limit_boxes")
        self.assertEqual(answer["common_box"]["y"], ["-3/2", "-1/2"])
        second["samples"][-1]["values"]["y"] = 1
        answer = self.run_tool()
        self.assertEqual(answer["conflict"]["observable"], "y")
        self.assertEqual(answer["conflict"]["id"], "second")
        self.assertEqual(answer["conflict"]["observed"], ["1/2", "3/2"])
        self.doc["branches"].reverse()
        self.assertEqual(self.run_tool()["conflict"], answer["conflict"])

    def test_generated_against_all_pairs(self):
        rng = random.Random(702)
        seen = set()
        for trial in range(36):
            ratio = Fraction(rng.randrange(6), 6)
            amplitude = Fraction(rng.randrange(5), 3)
            self.law.update(r=str(ratio), A={"x": str(amplitude)})
            rows = []
            for n in sorted(rng.sample(range(10), rng.randint(1, 6))):
                value = Fraction(rng.randint(-4, 4), 4)
                error = Fraction(rng.randint(0, 5), 4)
                rows.append({"n": n, "values": {"x": str(value)}, "errors": {"x": str(error)}})
            self.branch["samples"] = rows
            expected = pairwise_reference(rows, amplitude, ratio)
            with self.subTest(trial=trial, law=self.law, rows=rows):
                observed = self.run_tool()
                seen.add(observed["result"])
                if expected is None:
                    self.assertEqual(observed["result"], "inconsistent_samples")
                else:
                    self.assertEqual(observed["result"], "conditional_cauchy")
                    self.assertEqual(observed["common_box"]["x"], expected)
        self.assertEqual(seen, {"inconsistent_samples", "conditional_cauchy"})

    def test_extreme_ratio_and_last_level(self):
        names = [f"x{i}" for i in range(8)]
        self.doc["observables"] = names
        self.law.update(A=dict.fromkeys(names, "999999999999/999999999917"), r="999999999988/999999999989")
        value = "-999999999999/999999999961"
        error = "3/999999999959"
        sample = {"n": 40, "values": dict.fromkeys(names, value), "errors": dict.fromkeys(names, error)}
        self.doc["branches"] = [{"id": f"B{i}", "samples": [sample]} for i in range(8)]
        answer = self.run_tool()
        a = Fraction(self.law["A"][names[0]])
        q = 999999999989
        tail = a * Fraction((q - 1)**40, q**39)
        radius = Fraction(error) + tail
        self.assertEqual(answer["common_box"]["x7"], [str(Fraction(value) - radius), str(Fraction(value) + radius)])
        self.assertLess(len(json.dumps(answer, indent=2)), 262144)

    def test_validate_entire_input_including_after_conflict(self):
        self.branch["samples"][1]["values"]["x"] = 10
        self.branch["samples"][-1]["values"]["x"] = False
        self.run_tool(fail="samples[2].values.x")
        self.branch["samples"][-1]["values"]["x"] = 0
        self.doc["branches"].append(self.branch)
        self.run_tool(fail="branches[1].id")

    def test_rational_and_schema_errors(self):
        for bad in (True, None, 1.0, float("nan"), float("-inf"), "1/0", "3/04", "1.0", "1_0", "-1/2 ",
                    1000000000000, "1/1234567890123", [], {}):
            self.law["A"]["x"] = bad
            self.run_tool(fail="increments.A.x")
        self.law["A"]["x"] = 1
        for r in ("-1/100", "1", "3/2"):
            self.law["r"] = r
            self.run_tool(fail="increments.r")
        self.law["r"] = 0
        for bad, path in (({"branches": []}, "branches"), ({"observables": ["x", "x"]}, "observables[1]"),
                          ({"observables": ["x", "y"]}, "increments.A"), ({"family": " x"}, "family"),
                          ({"increments": None}, "increments"), ({"extra": True}, "input")):
            self.run_tool({**self.doc, **bad}, fail=path)
        for n in (0, -1, "1", 1.0, True, 41):
            self.branch["samples"][1]["n"] = n
            self.run_tool(fail="samples[1].n")
        self.branch["samples"][1].update(n=1, errors={"x": -1})
        self.run_tool(fail="samples[1].errors.x")
        self.branch["samples"][1]["errors"] = {}
        self.run_tool(fail="samples[1].errors")

    def test_malformed_json(self):
        for bad, message in ((b'{"x":0,"x":1}', "Duplicate"), (b'{"bad":', "JSON"), (b"\xff", "UTF-8"),
                             (b" " * 131073, "too large"), (b"[" * 2000, "JSON"),
                             (EXAMPLE.read_bytes().replace(b'"17/64"', b"9" * 10000), "values.x")):
            self.run_tool(bad, fail=message)


if __name__ == "__main__":
    unittest.main()
