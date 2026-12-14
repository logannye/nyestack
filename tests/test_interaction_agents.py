"""Exercise visible reads, exact row multiplicities and scheduled traces through the public CLI."""

from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
NAME = "model-agent-interactions"


class Agents(unittest.TestCase):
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
        self.assertEqual(response.returncode, {"verified": 0, "refuted": 1, "invalid": 2}[expected],
                         response.stderr + response.stdout[:500])
        if expected == "invalid":
            self.assertFalse(response.stdout)
            self.assertNotIn("Traceback", response.stderr)
            return response.stderr
        result = json.loads(response.stdout)
        self.assertEqual(result["status"], expected)
        return result["checks"] if skill == "bundle" else result["details"]

    def test_all_rows_and_repeated_draws(self):
        checks = []
        for i in range(16):
            bits = f"{i:04b}"
            outcomes = [int(bits[:j] + bits[(j + 1) % 4] + bits[j + 1:], 2) for j in range(4)]
            claim = dict(state=i, weights=[7 * outcomes.count(k) for k in range(16)])
            checks.append(dict(id=f"row-{i}", skill=NAME, problem=dict(self.example, claim=claim)))
        report = self.run_cli(dict(version=1, checks=checks), skill="bundle",
                              evidence={entry["id"]: self.evidence for entry in checks})
        for entry in checks:
            row = report[entry["id"]]["details"]
            self.assertEqual(row["scale"], 4)
            self.assertEqual([7 * v for v in row["weights"]], entry["problem"]["claim"]["weights"])
        claim = dict(state=12, weights=[int(i in (8, 12, 13)) for i in range(16)])
        witness = self.run_cli(dict(self.example, claim=claim), "refuted")
        self.assertEqual((witness["destination"], witness["actual"], witness["claimed"]), (8, "1/4", "1/3"))

    def test_relabeling_preserves_joint_path(self):
        checks = []
        for i, perm in enumerate(permutations(range(4))):
            inputs = [[perm.index((j + 1) % 4)] for j in perm]
            states = [int("".join(bits[j] for j in perm), 2) for bits in ("1100", "1000", "0000")]
            system = dict(self.example["system"], inputs=inputs)
            claim = dict(states=states, sites=[perm.index(1), perm.index(0)], legal=True)
            checks.append(dict(id=f"case-{i}", skill=NAME, problem=dict(system=system, claim=claim)))
        report = self.run_cli(dict(version=1, checks=checks), skill="bundle",
                              evidence={entry["id"]: self.evidence for entry in checks})
        self.assertEqual(len(report), 24)
        self.assertTrue(all(v["details"]["probability"] == "1/16" for v in report.values()))

    def test_joint_and_unobserved_draws(self):
        claim = self.example["claim"]
        self.assertEqual(self.run_cli(self.example)["probability"], "1/16")
        claim.update(states=[12, 12])
        self.assertEqual(self.run_cli(self.example)["probability"], "1/2")
        claim.update(sites=[0])
        self.assertEqual(self.run_cli(self.example)["probability"], "1/4")
        claim.update(states=[12, 8, 0], sites=[1, 2])
        failure = self.run_cli(self.example, "refuted")
        self.assertEqual((failure["tick"], failure["site"], failure["allowed"]), (2, 2, [8]))
        self.assertEqual(failure["reads"], [dict(site=2, inputs=[3], index=0, write=0)])
        claim.update(legal=False)
        self.assertEqual(self.run_cli(self.example)["probability"], "0")

    def test_sweep_reads_and_parallel_control(self):
        claim = self.example["claim"]
        claim.update(states=[12, 9])
        result = self.run_cli(self.example, "refuted")
        self.assertEqual(result["allowed"], [8, 12, 13])
        self.assertEqual([r["index"] for r in result["reads"]], [1, 0, 0, 1])
        self.example["system"]["schedule"] = "parallel"
        self.assertEqual(self.run_cli(self.example)["probability"], "1")
        self.example["system"].update(inputs=[[1], [0]], rules=["01", "01"], schedule=[0, 1])
        claim.update(states=[2, 1])
        result = self.run_cli(self.example, "refuted")
        self.assertEqual(result["allowed"], [0])
        self.assertEqual([r["index"] for r in result["reads"]], [0, 0])
        self.example["system"]["schedule"] = [1, 0]
        self.assertEqual(self.run_cli(self.example, "refuted")["allowed"], [3])

    def test_input_order_self_and_constant(self):
        system = self.example["system"]
        system.update(inputs=[[1, 0], []], rules=["0011", "1"], schedule="parallel")
        self.example["claim"].update(states=[2, 1, 3])
        self.run_cli(self.example)
        system["inputs"][0].reverse()
        self.assertEqual(self.run_cli(self.example, "refuted")["allowed"], [3])

    def test_diagnostics_and_neighbor(self):
        system = self.example["system"]
        for field, value in (("inputs", [[0, 0], [1], [2], [3]]), ("inputs", [[4], [1], [2], [3]]),
                             ("rules", ["X1"] * 4), ("rules", ["0"] * 4), ("version", True),
                             ("schedule", [0, 1, 2, 2]), ("schedule", [0, 1]), ("schedule", "serial")):
            query = dict(self.example, system=dict(system, **{field: value}))
            self.assertIn("system." + field, self.run_cli(query, "invalid"))
        for key, claim in (("states", dict(states=[16, 2], legal=False)),
                           ("sites", dict(states=[0, 1, 2], sites=[1, 4], legal=False)),
                           ("legal", dict(states=[2, 1], legal=1)),
                           ("weights", dict(state=1, weights=[0] * 16)),
                           ("weights", dict(state=1, weights=[True] * 16))):
            self.assertIn("claim." + key, self.run_cli(dict(self.example, claim=claim), "invalid"))
        self.assertIn("recompute", self.run_cli(self.example, "invalid", evidence={"recompute": 1}))
        self.example["claim"]["states"] = [0] * 129
        self.run_cli(self.example)
        self.example["claim"]["states"].append(0)
        self.assertIn("states", self.run_cli(self.example, "invalid"))


if __name__ == "__main__":
    unittest.main()
