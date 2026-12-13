"""Exercise the metric completion CLI against direct triangle checks and exact witnesses."""
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/test-emergent-geometry"
TOOL = SKILL / "scripts/geometry.py"
EXAMPLE = SKILL / "examples/example.json"


class Geometry(unittest.TestCase):
    def run_tool(self, data, fail=None):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        p = subprocess.run([sys.executable, "-IB", TOOL, "-"], input=raw, capture_output=True, timeout=10)
        if fail:
            self.assertEqual(p.returncode, 2)
            self.assertFalse(p.stdout)
            self.assertIn(fail, p.stderr.decode())
            self.assertIn(b"examples/example.json", p.stderr)
            self.assertNotIn(b"Traceback", p.stderr)
            return
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(p.stderr)
        report = json.loads(p.stdout)
        self.assertEqual(report["input_sha256"], sha256(raw).hexdigest())
        self.assertEqual(report["scope"], "finite_labeled_metrics")
        return report

    def test_example_and_held_out_blindness(self):
        base = self.run_tool(EXAMPLE.read_bytes())
        p = subprocess.run([sys.executable, "-IB", "scripts/geometry.py", "examples/example.json"],
                           cwd=SKILL, check=True, capture_output=True, timeout=10)
        self.assertEqual(json.loads(p.stdout), base)
        self.assertEqual(base["result"], "ambiguous")
        self.assertEqual(base["missing"], [dict(pair=["A", "C"], lower="0", lower_attained=False,
                                                 upper="2", forced=False)])
        self.assertEqual(base["diagnostics"], [dict(pair=["A", "C"], value="1", status="compatible")])
        doc = json.loads(EXAMPLE.read_bytes())
        for value, status in (("1/999999999999", "compatible"), (2, "compatible"), (3, "excluded")):
            doc["held_out"][0][2] = value
            report = self.run_tool(doc)
            self.assertEqual(report["diagnostics"][0]["status"], status)
            self.assertEqual(report["jointly_compatible"], status == "compatible")
            for key in ("missing", "conflicts", "result"):
                self.assertEqual(report[key], base[key])
        self.assertEqual(report["joint_conflicts"], [
            dict(pair=["A", "C"], value="3", shortest="2", path=["A", "B", "C"])])
        doc["held_out"] = []
        self.assertEqual(self.run_tool(doc)["missing"], base["missing"])

    def test_forced_and_nearby_ambiguous(self):
        graph = dict(vertices=list("ABCD"), observed=[["A", "B", 1], ["B", "C", 1],
                     ["C", "D", 1], ["D", "A", 3]], held_out=[["A", "C", 2]])
        report = self.run_tool(graph)
        self.assertEqual(report["result"], "unique")
        self.assertEqual(report["missing"], [dict(pair=list(pair), lower="2", lower_attained=True,
                                                 upper="2", forced=True) for pair in ("AC", "BD")])
        graph["observed"][-1][2] = 2
        graph["held_out"][0][2] = "2/2"
        report = self.run_tool(graph)
        self.assertEqual(report["result"], "ambiguous")
        self.assertEqual(report["missing"][0]["lower"], "1")
        self.assertEqual(report["missing"][0]["upper"], "2")
        self.assertTrue(report["jointly_compatible"])
        self.assertEqual(report["diagnostics"][0]["value"], "1")
        graph["held_out"][0][2] = "9/10"
        self.assertEqual(self.run_tool(graph)["diagnostics"][0]["status"], "excluded")

    def test_relabel_and_reverse_long_edge(self):
        for i, j, k in (("A", "B", "C"), ("A", "C", "B"), ("tail", "z", "n")):
            graph = dict(vertices=[j, k, i], observed=[[j, i, 1], [k, j, "9/2"]], held_out=[[k, i, 3]])
            report = self.run_tool(graph)
            self.assertEqual(report["missing"], [dict(pair=sorted([i, k]), lower="7/2",
                                                     lower_attained=True, upper="11/2", forced=False)])
            self.assertEqual(report["diagnostics"][0]["status"], "excluded")
            graph["vertices"].reverse()
            graph["observed"] = [[v, u, d] for u, v, d in reversed(graph["observed"])]
            self.assertEqual(self.run_tool(graph)["missing"], report["missing"])

    def test_joint_incompatibility_without_individual_failures(self):
        doc = dict(vertices=list("ABCD"), observed=[["A", "B", 1], ["B", "C", 1], ["C", "D", 1]],
                   held_out=[["A", "C", 2], ["A", "D", "1/2"]])
        report = self.run_tool(doc)
        self.assertTrue(all(row["status"] == "compatible" for row in report["diagnostics"]))
        self.assertFalse(report["jointly_compatible"])
        self.assertEqual(report["joint_conflicts"], [
            dict(pair=["A", "C"], value="2", shortest="3/2", path=["A", "D", "C"])])
        doc["held_out"][1][2] = 1
        self.assertTrue(self.run_tool(doc)["jointly_compatible"])

    def test_path_conflict_beyond_observed_triangles(self):
        doc = dict(vertices=list("ABCD"), observed=[["A", "B", "1/2"], ["B", "C", 1], ["C", "D", 1],
                                                    ["A", "D", 3]], held_out=[["A", "C", 1]])
        report = self.run_tool(doc)
        self.assertEqual(report["result"], "inconsistent")
        self.assertEqual(report["conflicts"], [
            dict(pair=["A", "D"], value="3", shortest="5/2", path=["A", "B", "C", "D"])])
        for field in ("missing", "diagnostics", "joint_conflicts", "jointly_compatible"):
            self.assertIsNone(report[field])

    def test_exact_threshold(self):
        n = 999999999999
        for p, q, sign in ((n, n-1, 1), (n-1, n, -1)):
            graph = dict(vertices=list("ABC"), observed=[["A", "B", f"{p-1}/{p}"], ["B", "C", f"1/{q}"]],
                         held_out=[["A", "C", 1]])
            report = self.run_tool(graph)
            self.assertEqual(Fraction(report["missing"][0]["upper"]), 1 + Fraction(sign, n*(n-1)))
            self.assertEqual(report["jointly_compatible"], sign > 0)
            self.assertEqual(report["diagnostics"][0]["status"], "compatible" if sign > 0 else "excluded")

    def test_direct_enumeration_on_half_unit_grid(self):
        labels = list("ABCD")
        observed = ("AB", "BC", "CD")
        missing = ("AC", "AD", "BD")
        triangles = [["".join(e) for e in combinations(t, 2)] for t in combinations(labels, 3)]
        for lengths in product((1, 2), repeat=3):
            grid = range(1, 2*sum(lengths)+1)
            possible = {pair: set() for pair in missing}
            for values in product(grid, repeat=3):
                sides = dict(zip(observed, (2*d for d in lengths))) | dict(zip(missing, values))
                triples = [[sides[pair] for pair in t] for t in triangles]
                if all(2*max(t) <= sum(t) for t in triples):
                    for pair, value in zip(missing, values):
                        possible[pair].add(value)
            graph = dict(vertices=labels, observed=[[*pair, d] for pair, d in zip(observed, lengths)], held_out=[])
            report = self.run_tool(graph)
            self.assertEqual(["".join(r["pair"]) for r in report["missing"]], list(missing))
            for row in report["missing"]:
                a, b = Fraction(row["lower"]), Fraction(row["upper"])
                accepted = {x for x in grid if 2*a <= x <= 2*b}
                self.assertEqual(accepted, possible["".join(row["pair"])], graph)

    def test_extrema(self):
        one = self.run_tool(dict(vertices=["a"], observed=[], held_out=[]))
        self.assertEqual((one["result"], one["missing"]), ("unique", []))
        labels = [f"v{i:047}" for i in range(24)]
        chain = [[labels[i], labels[i+1], f"1/{999999999999-i}"] for i in range(23)]
        raw = json.dumps(dict(vertices=labels, observed=chain, held_out=[])).encode()
        report = self.run_tool(raw.ljust(131072))
        self.assertEqual(len(report["missing"]), 253)
        end = next(r for r in report["missing"] if r["pair"] == [labels[0], labels[-1]])
        self.assertEqual(Fraction(end["upper"]), sum(Fraction(1, 999999999999-i) for i in range(23)))
        full = [[u, v, 999999999999] for u, v in combinations(labels, 2)]
        self.assertEqual(self.run_tool(dict(vertices=labels, observed=full, held_out=[]))["result"], "unique")

    def test_invalid_inputs(self):
        for raw, field in ((b'{"vertices":0,"vertices":1}', "duplicate"), (b"{", "JSON"),
                           (b"\xff", "JSON"), (b" "*131073, "too large"), (b"["*2000, "JSON")):
            self.run_tool(raw, fail=field)
        doc = json.loads(EXAMPLE.read_bytes())
        for patch, field in ((dict(extra=0), "exactly"), (dict(vertices=["A", "A"]), "vertices[1]"),
                             (dict(vertices=[]), "24"), (dict(vertices=list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")), "24"),
                             (dict(vertices=["A", {}]), "vertices[1]"), (dict(observed=[["A", "B", 1]]), "no path"),
                             (dict(held_out=[["B", "A", 2]]), "only one role"),
                             (dict(observed=[["A", "B", 1], ["B", "A", 1]]), "repeats"),
                             (dict(held_out=[["A", "A", 1]]), "self-pair"),
                             (dict(held_out=[["A", "D", 1]]), "unknown"), (dict(held_out=[[]]), "held_out[0]")):
            self.run_tool(doc | patch, fail=field)
        for bad in (False, True, -1, 0, 1.0, "1/0", "00", "01/2", "-1/-1", 10**12, "1.0", "1e1", " 1",
                    "0/2", None, float("inf"), float("nan"), {}, []):
            doc["observed"][0][2] = bad
            self.run_tool(doc, fail="observed[0][2]")


if __name__ == "__main__":
    unittest.main()
