"""Check recurrence, periodicity and unbounded first passage at the public CLI."""

from fractions import Fraction
from itertools import combinations, permutations, product
import json
from math import gcd
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
NAME = "analyze-stochastic-dynamics"
EXAMPLES = SKILLS / NAME / "examples"


def chain(rows, **claims):
    system = dict(kind="chain", version=1, scale=sum(rows[0]), labels=[0] * len(rows),
                  rows=[[dict(action=0, reward=0, weights=row)] for row in rows])
    return dict(system=system, claim=dict(action=0, **claims))


def minimal_closed(rows):
    # List all minimal nonempty closed subsets and enumerate their simple cycles.
    nodes = set(range(len(rows)))
    result = []
    for size in range(1, len(nodes) + 1):
        for group in combinations(sorted(nodes), size):
            if any(set(c["states"]) <= set(group) for c in result):
                continue
            if any(rows[i][j] for i in group for j in nodes.difference(group)):
                continue
            lengths = [k for k in range(1, size + 1) for path in permutations(group, k)
                       if all(rows[path[j - 1]][path[j]] for j in range(k))]
            result.append(dict(states=list(group), period=gcd(*lengths)))
    return sorted(result, key=lambda c: c["states"])


class Stochastic(unittest.TestCase):
    def run_cli(self, problem, status="verified", evidence=None, mode=NAME):
        if evidence is None:
            evidence = json.loads((EXAMPLES / "evidence.json").read_bytes())
        with tempfile.TemporaryDirectory() as wd:
            for name, obj in (("problem", problem), ("request", evidence)):
                (Path(wd) / name).write_text(json.dumps(obj))
            p = subprocess.run([sys.executable, "-IB", RUNNER, mode, "problem", "request"],
                               capture_output=True, text=True, cwd=wd, timeout=15)
        self.assertEqual(p.returncode, {"verified": 0, "invalid": 2}.get(status, 1), p.stderr + p.stdout[:500])
        if status == "invalid":
            self.assertFalse(p.stdout)
            self.assertNotIn("Traceback", p.stderr)
            return p.stderr
        answer = json.loads(p.stdout)
        self.assertEqual(answer["status"], status)
        return answer["checks"] if mode == "bundle" else answer["details"]

    def test_repeated_attempts_and_unreachable_target(self):
        example = json.loads((EXAMPLES / "problem.json").read_bytes())
        result = self.run_cli(example)
        self.assertEqual(result["reachable_classes"], [0, 1])
        self.assertEqual((result["hit"], result["mean_ticks"]), ("2/3", "infinite"))
        example["claim"]["hit"] = "1/2"
        self.assertEqual(self.run_cli(example, "refuted")["hit"], "2/3")
        example["claim"].update(initial=2, hit=0)
        result = self.run_cli(example)
        self.assertEqual(result["reachable_classes"], [1])
        self.assertEqual(result["hit"], "0")
        example["claim"].update(initial=0, targets=[1, 2], hit=1)
        self.assertEqual(self.run_cli(example)["mean_ticks"], "4/3")
        example["claim"].update(targets=[0])
        self.assertEqual(self.run_cli(example)["mean_ticks"], "0")

    def test_transient_cycle_and_rare_escape(self):
        # Success in one step with probability 1/2, restart after two with probability 1/4.
        rows = [[0, 1, 1, 0], [1, 0, 0, 1], [0, 0, 2, 0], [0, 0, 0, 2]]
        d = self.run_cli(chain(rows, initial=0, targets=[2], hit="2/3"))
        self.assertEqual(d["mean_ticks"], "infinite")
        d = self.run_cli(chain(rows, initial=0, targets=[2, 3], hit=1))
        self.assertEqual(d["mean_ticks"], "2")
        # A finite observation window can miss an almost sure escape.
        rows = [[999999, 1], [0, 1000000]]
        d = self.run_cli(chain(rows, initial=0, targets=[1], hit="999999/1000000"), "refuted")
        self.assertEqual((d["hit"], d["mean_ticks"]), ("1", "1000000"))
        self.assertTrue(d["converges"])

    def test_ruin_probabilities_and_times_against_closed_forms(self):
        # A walk stops at 0 or 8. Interior up/down odds are 2:1 or 1:1.
        cases, expected = [], {}
        for up in (2, 1):
            rows = [[0] * 9 for _ in range(9)]
            rows[0][0] = rows[8][8] = 1 + up
            for i in range(1, 8):
                rows[i][i - 1], rows[i][i + 1] = 1, up
            for i in range(9):
                key = f"walk-{up}-{i}"
                if up == 2:
                    hit = str((1 - Fraction(1, 2) ** i) / (1 - Fraction(1, 2) ** 8))
                    targets, mean = [8], "0" if i == 8 else "infinite"
                else:
                    hit, targets, mean = "1", [0, 8], str(i * (8 - i))
                expected[key] = (hit, mean)
                cases.append(dict(id=key, skill=NAME, problem=chain(rows, initial=i, targets=targets, hit=hit)))
        results = self.run_cli(dict(version=1, checks=cases), mode="bundle",
                               evidence={k: dict(recompute=True) for k in expected})
        self.assertEqual({k: (v["details"]["hit"], v["details"]["mean_ticks"]) for k, v in results.items()},
                         expected)

    def test_periodic_chain_has_a_unique_stationary_law(self):
        rows = [[0, 1], [1, 0]]
        d = self.run_cli(chain(rows, stationary=["1/2", "1/2"]))
        self.assertTrue(d["stationary"])
        self.assertEqual(d["classes"], [{"states": [0, 1], "period": 2}])
        self.assertTrue(d["unique"])
        self.assertFalse(self.run_cli(chain(rows, converges=True), "refuted")["converges"])
        self.assertEqual(self.run_cli(chain(rows, stationary=[1, 0]), "refuted")["image"], ["0", "1"])
        rows = [[1, 2], [1, 2]]
        d = self.run_cli(chain(rows, stationary=["1/3", "2/3"]))
        self.assertTrue(d["converges"])
        self.assertEqual(d["image"], ["1/3", "2/3"])

    def test_classes_against_minimal_sets_and_simple_cycles(self):
        rows = [r for r in product(range(3), repeat=3) if sum(r) == 2]
        systems = list(product(rows, repeat=3))
        self.assertEqual(len(systems), 216)
        for offset in range(0, len(systems), 32):
            checks, classes = [], {}
            for i, matrix in enumerate(systems[offset:offset + 32]):
                key = f"chain-{i}"
                classes[key] = minimal_closed(matrix)
                checks.append(dict(id=key, skill=NAME, problem=chain(matrix, unique=len(classes[key]) == 1)))
            results = self.run_cli(dict(version=1, checks=checks), mode="bundle",
                                   evidence={k: dict(recompute=True) for k in classes})
            self.assertEqual({k: v["details"]["classes"] for k, v in results.items()}, classes)

    def test_multiple_absorbers_and_fixed_action(self):
        p = chain([[1, 0], [0, 1]], unique=True)
        self.assertFalse(self.run_cli(p, "refuted")["unique"])
        self.run_cli(dict(p, claim=dict(action=0, stationary=["7/8", "1/8"])))
        p["claim"]["action"] = 7
        rows = p["system"]["rows"]
        rows[0].append(dict(action=7, weights=[1, 0], reward=0))
        self.assertIn("state 1", self.run_cli(p, "invalid"))
        rows[1].append(dict(action=7, weights=[1, 0], reward=0))
        self.assertTrue(self.run_cli(p)["unique"])

    def test_copy_ring_uses_the_actual_schedule(self):
        p = dict(system=dict(version=1, kind="agents", inputs=[[1], [2], [3], [0]],
                             rules=["01"] * 4, schedule="random"),
                 claim=dict(action=0, initial=12, targets=[0, 15], hit=1))
        d = self.run_cli(p)
        self.assertEqual([c["states"] for c in d["classes"]], [[0], [15]])
        p["system"]["schedule"] = "parallel"
        self.assertEqual(self.run_cli(p, "refuted")["hit"], "0")

    def test_size_boundary_and_validation_precedence(self):
        for n in (64, 65):
            rows = [[int(j == (i + 1) % n) for j in range(n)] for i in range(n)]
            p = chain(rows, initial=0, targets=[n - 1], hit=1)
            if n == 64:
                d = self.run_cli(p)
                self.assertEqual((d["classes"][0]["period"], d["mean_ticks"]), (64, "63"))
            else:
                self.assertIn("64", self.run_cli(p, "unresolved")["reason"])
                p["claim"]["targets"] = [n]
                self.assertIn("targets", self.run_cli(p, "invalid"))

    def test_strict_input_and_evidence(self):
        rows = [[0, 1], [1, 0]]
        for field, value in (("action", True), ("unique", 1), ("converges", "yes"), ("stationary", [-1, 2]),
                             ("stationary", ["1/3", "1/3"]), ("stationary", [1]),
                             ("hit", "2/1"), ("hit", "1/0"), ("hit", True),
                             ("targets", [0, 0]), ("targets", []), ("initial", -1)):
            p = chain(rows, initial=0, targets=[1], hit=1) if field in ("hit", "targets", "initial") else chain(rows)
            p["claim"][field] = value
            if field == "action":
                p["claim"]["converges"] = False
            self.assertIn("claim." + field, self.run_cli(p, "invalid"))
        self.assertIn("claim", self.run_cli(chain(rows, unique=True, matrix=rows), "invalid"))
        for evidence in ({}, {"recompute": 1}, {"recompute": True, "hit": 1}):
            self.assertIn("evidence", self.run_cli(chain(rows, unique=True), "invalid", evidence))


if __name__ == "__main__":
    unittest.main()
