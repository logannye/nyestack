"""Check threshold waves and least closure via independent enumeration of closed supersets."""

from itertools import permutations, product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
NAME = "trace-cascades"
REQUEST = {"recompute": True}


def problem(weights, thresholds, seeds, active):
    system = dict(version=1, kind="threshold", weights=weights, thresholds=thresholds, seeds=seeds)
    return dict(system=system, claim=dict(active=active))


def smallest_closed(weights, thresholds, seeds):
    nodes = range(len(weights))
    closed = []
    for bits in product((0, 1), repeat=len(weights)):
        group = {i for i in nodes if bits[i]}
        if group.issuperset(seeds) and all(
            sum(weights[i][j] for i in group) < thresholds[j] for j in nodes if j not in group
        ):
            closed.append(group)
    return sorted(set.intersection(*closed))


class Cascades(unittest.TestCase):
    def replay(self, task, expected="verified", evidence=REQUEST, mode=NAME):
        with tempfile.TemporaryDirectory() as tmp:
            for key, data in (("problem", task), ("evidence", evidence)):
                (Path(tmp) / key).write_text(json.dumps(data))
            result = subprocess.run([sys.executable, "-IB", SKILLS / "engineering-mode/scripts/science.py",
                                     mode, "problem", "evidence"], cwd=tmp, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, {"verified": 0, "refuted": 1, "unresolved": 1, "invalid": 2}[expected],
                         result.stderr + result.stdout[:500])
        if expected == "invalid":
            self.assertFalse(result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], expected)
        return report["details"] if mode == NAME else report["checks"]

    def test_closed_supersets_on_all_three_node_digraphs_without_loops(self):
        nodes = range(3)
        cases = []
        for bits in product((0, 1), repeat=6):
            weights = [[0] * 3 for _ in nodes]
            for (i, j), value in zip(permutations(nodes, 2), bits):
                weights[i][j] = value
            for mask in range(8):
                seeds = [i for i in nodes if mask & (1 << i)]
                expected = smallest_closed(weights, [1, 2, 1], seeds)
                cases.append(problem(weights, [1, 2, 1], seeds, expected))
        self.assertEqual(len(cases), 512)
        for start in range(0, len(cases), 32):
            checks = [dict(id=f"x{i}", skill=NAME, problem=p) for i, p in enumerate(cases[start:start + 32])]
            reports = self.replay(dict(version=1, checks=checks), mode="bundle",
                                  evidence={c["id"]: REQUEST for c in checks})
            self.assertEqual(len(reports), len(checks))
            for c in checks:
                self.assertEqual(reports[c["id"]]["details"]["active"], c["problem"]["claim"]["active"])

    def test_propagation_threshold_and_common_shock(self):
        examples = SKILLS / NAME / "examples"
        task = json.loads((examples / "problem.json").read_bytes())
        result = self.replay(task, evidence=json.loads((examples / "evidence.json").read_bytes()))
        self.assertEqual(result["waves"], [[0], [1, 2], [3]])
        self.assertEqual(result["activations"][-1], dict(node=3, wave=2, contributors=[1, 2], weight=3, threshold=3))
        self.assertEqual(result["blocked"], [dict(node=4, weight=1, shortfall=1)])
        task["system"]["thresholds"][3] = 4
        stopped = self.replay(task, "refuted")
        self.assertEqual(stopped["active"], [0, 1, 2])
        self.assertEqual(stopped["extra"], [3])
        task["system"]["thresholds"][3] = 3
        task["system"]["seeds"] = [0, 1, 2, 3]
        self.assertEqual(self.replay(task)["waves"], [[0, 1, 2, 3]])
        task["system"]["seeds"] = [4, 3, 2, 1, 0]
        shock = self.replay(task, "refuted")
        self.assertEqual(shock["missing"], [4])
        self.assertEqual(shock["waves"], [[0, 1, 2, 3, 4]])
        self.assertEqual(shock["activations"], [])

    def test_self_support_and_unseeded_cycles(self):
        task = problem([[10, 1], [1, 10]], [1, 1], [], [1, 0])
        self.assertEqual(self.replay(task, "refuted")["waves"], [[]])
        task["system"]["seeds"] = [1]
        self.assertEqual(self.replay(task)["waves"], [[1], [0]])

    def test_sources_contribute_once_across_waves(self):
        task = problem([[0, 1, 1], [0, 0, 1], [0, 0, 0]], [1, 1, 3], [0], [1, 0])
        self.assertEqual(self.replay(task)["blocked"], [dict(node=2, weight=2, shortfall=1)])
        task["system"]["thresholds"][2] = 2
        detail = self.replay(task, "refuted")
        self.assertEqual(detail["waves"], [[0], [1], [2]])
        self.assertEqual(detail["activations"][-1]["contributors"], [0, 1])

    def test_maximum_chain_propagates_in_reverse_index_order(self):
        ids = list(range(256))
        weights = [[int(i == j + 1) for j in ids] for i in ids]
        task = problem(weights, [1] * 256, [255], ids)
        result = self.replay(task)
        self.assertEqual(result["waves"], [[i] for i in reversed(ids)])
        self.assertEqual(result["activations"][-1]["wave"], 255)
        self.assertEqual(result["blocked"], [])

    def test_large_weights_and_witness_budget(self):
        seeds = list(range(64))
        weights = [[10**9] * 128 for _ in range(128)]
        task = problem(weights, [10**9] * 128, seeds, list(range(128)))
        result = self.replay(task)
        self.assertEqual(result["activations"][0]["weight"], 64 * 10**9)
        task = problem([[1] * 129 for _ in range(129)], [1] * 129, seeds, [])
        for sender in range(1, 64):
            task["system"]["weights"][sender][128] = 0
        unresolved = self.replay(task, "unresolved")
        self.assertIn("4096", unresolved["reason"])
        self.assertNotIn("active", unresolved)
        task["system"]["weights"][-1][-1] = -1
        self.assertIn("weights[128][128]", self.replay(task, "invalid"))

    def test_reject_invalid_fields_before_grading(self):
        task = problem([[0, 1], [0, 0]], [1, 1], [0], [0, 1])
        for field, value in (("kind", "chain"), ("version", True), ("delays", []),
                             ("seeds", [0, 0]), ("seeds", [-1]), ("thresholds", [1, 0]),
                             ("thresholds", [True, 1]), ("weights", [[0, 1], [0]]),
                             ("weights", [[0, 1], [0, 10**9 + 1]])):
            wrong = dict(task, system=dict(task["system"], **{field: value}))
            self.assertIn("system", self.replay(wrong, "invalid"))
        for active in ([1, 1], [True], [2], ["1"]):
            self.assertIn("claim.active", self.replay(dict(task, claim=dict(active=active)), "invalid"))
        for evidence in ({}, {"recompute": 1}, {"recompute": True, "seeds": []}):
            self.assertIn("evidence", self.replay(task, "invalid", evidence))


if __name__ == "__main__":
    unittest.main()
