"""Exercise the reduction CLI against independent outcome counts, interventions and bad claims."""

from collections import Counter
from fractions import Fraction
from itertools import combinations_with_replacement, product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
NAME = "verify-coarse-graining"


def ring(n):
    return dict(version=1, kind="agents", inputs=[[(i + 1) % n] for i in range(n)],
                rules=["01"] * n, schedule="random")


def ring_features(bits):
    walls = sum(bit != bits[i - 1] for i, bit in enumerate(bits))
    return (sum(bits), walls)


def action(index, weights, reward=0):
    return dict(action=index, weights=weights, reward=reward)


def problem(system, grouping, exact=True):
    return dict(system=system, claim=dict(exact=exact, partition=grouping))


class Reduction(unittest.TestCase):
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

    def test_compare_every_three_state_two_draw_chain(self):
        # Each transition samples one of two equally likely indices. Compare the multiset
        # of destination IDs directly, including repetitions and reordered input states.
        blocks = [1, 0, 1]
        draws = list(combinations_with_replacement(range(3), 2))
        cases = list(product(draws, repeat=3))
        for offset in range(0, len(cases), 27):
            checks = []
            law = {}
            for i, outcomes in enumerate(cases[offset:offset + 27]):
                key = f"case{i}"
                law[key] = [sorted(blocks[z] for z in row) for row in outcomes]
                rows = [[action(3, [row.count(k) for k in range(3)])] for row in outcomes]
                system = dict(kind="chain", version=1, labels=[0, 0, 0], scale=2, rows=rows)
                checks.append(dict(id=key, skill=NAME,
                                   problem=problem(system, blocks, law[key][0] == law[key][2])))
            results = self.run_cli(dict(version=1, checks=checks), skill="bundle",
                                   evidence={key: self.evidence for key in law})
            for key, expected in law.items():
                actual = results[key]["details"]
                if expected[0] != expected[2]:
                    witness = actual["witness"]
                    self.assertEqual(witness["states"], [0, 2])
                    self.assertEqual(witness["action"], 3)
                    counts = [expected[x].count(witness["destination"]) for x in [0, 2]]
                    self.assertNotEqual(*counts)
                    self.assertEqual(witness["weights"], counts)
                    self.assertEqual(witness["values"], [str(Fraction(k, 2)) for k in counts])
                    self.assertNotIn("quotient", actual)
                else:
                    rows = actual["quotient"]["rows"]
                    for i, expected_row in enumerate(expected):
                        self.assertEqual(rows[blocks[i]], [action(3, [expected_row.count(j) for j in (0, 1)])])

    def test_every_intervention_label_reward_and_menu(self):
        rows = [[action(7, [1, 0, 0], -2)], [action(7, [0, 1, 0], -2)], [action(1, [0, 0, 1])]]
        chain = dict(kind="chain", version=1, labels=[3, 3, 4], rows=rows, scale=1)
        query = problem(chain, [0, 0, 1])
        self.assertEqual(self.run_cli(query)["quotient"]["labels"], [3, 4])
        chain["labels"][0] = 4
        self.assertEqual(self.run_cli(query, "refuted")["witness"]["kind"], "label")
        chain["labels"][0] = 3
        rows[1][0]["reward"] = 2
        w = self.run_cli(query, "refuted")["witness"]
        self.assertEqual((w["kind"], w["action"], w["values"]), ("reward", 7, [-2, 2]))
        rows[1][0]["reward"] = -2
        rows[0].append(action(2, [1, 0, 0]))
        self.assertEqual(self.run_cli(query, "refuted")["witness"]["kind"], "actions")
        rows[1].insert(0, action(2, [0, 0, 1]))
        w = self.run_cli(query, "refuted")["witness"]
        self.assertEqual((w["kind"], w["action"], w["values"]), ("mass", 2, ["1", "0"]))
        rows[1][0]["weights"] = [0, 1, 0]
        quotient = self.run_cli(query)["quotient"]
        self.assertEqual(quotient["rows"][0], [action(2, [1, 0]), action(7, [1, 0], -2)])
        self.assertEqual(self.run_cli(problem(quotient, [0, 1]))["quotient"], quotient)

    def test_one_unit_of_mass_under_a_second_action_breaks_the_merge(self):
        fixed = action(0, [0, 0, 1000000])
        rows = [[fixed, action(7, [0, 999999, 1])], [fixed, action(7, [1000000, 0, 0])], [fixed]]
        chain = dict(kind="chain", version=1, labels=[0, 0, 0], rows=rows, scale=1000000)
        query = problem(chain, [1, 1, 0])
        witness = self.run_cli(query, "refuted")["witness"]
        self.assertEqual((witness["action"], witness["destination"]), (7, 0))
        self.assertEqual(witness["values"], ["1/1000000", "0"])
        rows[1][1]["weights"] = [999999, 0, 1]
        self.assertEqual(self.run_cli(query)["quotient"]["rows"][1][1], action(7, [1, 999999]))

    def test_ring_quotient_against_single_site_outcomes(self):
        self.assertEqual(self.example, problem(ring(4), "count-links"))
        for n in (4, 5):
            details = self.run_cli(problem(ring(n), "count-links"))
            quotient = details["quotient"]
            expected = {}
            for state in product((0, 1), repeat=n):
                law = Counter()
                for site in range(n):
                    after = list(state)
                    after[site] = state[(site + 1) % n]
                    law[ring_features(after)] += 1
                self.assertEqual(expected.setdefault(ring_features(state), law), law)
            keys = sorted(expected)
            self.assertEqual(details["features"], [list(t) for t in keys])
            self.assertEqual(details["partition"], [keys.index(ring_features(s)) for s in product((0, 1), repeat=n)])
            self.assertEqual(quotient["scale"], n)
            for state, row in zip(keys, quotient["rows"], strict=True):
                self.assertEqual(row, [action(0, [expected[state][dest] for dest in keys])])

    def test_failed_projection_repair_and_boundary(self):
        query = problem(ring(4), "count", False)
        result = self.run_cli(query)
        self.assertFalse(result["exact"])
        self.assertEqual(result["witness"]["values"], ["1/4", "1/2"])
        query["system"]["schedule"] = "parallel"
        self.assertTrue(self.run_cli(query, "refuted")["exact"])
        failure = self.run_cli(problem(ring(6), "count-links"), "refuted")
        w = failure["witness"]
        self.assertEqual((w["states"], w["values"]), ([5, 9], ["1/6", "0"]))
        self.assertEqual(failure["features"][w["destination"]], [3, 2])

    def test_smallest_and_largest_binary_populations(self):
        one = self.run_cli(problem(ring(1), "count-links"))
        self.assertEqual(one["features"], [[0, 0], [1, 0]])
        self.assertEqual(self.run_cli(problem(ring(8), [0] * 256))["quotient"]["rows"], [[action(0, [8])]])
        identity = list(range(256))
        q = self.run_cli(problem(ring(8), identity))["quotient"]
        self.assertEqual(self.run_cli(problem(q, identity))["quotient"], q)

    def test_incomplete_or_ambiguous_inputs(self):
        for grouping in ([False, 1], [0], [], [0, 1, 0], [-1, 0], [1, 1], [0, 2], {}, "counts"):
            with self.subTest(grouping=grouping):
                self.assertIn("partition", self.run_cli(problem(ring(1), grouping), "invalid"))
        chain = dict(kind="chain", version=1, labels=[1], rows=[[action(1, [1])]], scale=1)
        self.assertIn("partition", self.run_cli(problem(chain, "count"), "invalid"))
        self.assertIn("claim.exact", self.run_cli(problem(ring(2), "count", 1), "invalid"))
        for extra in ({}, {"recompute": 1}, {"recompute": True, "partition": [0]}):
            self.assertIn("evidence", self.run_cli(self.example, "invalid", evidence=extra))
        self.example["claim"]["policy"] = [0]
        self.assertIn("claim", self.run_cli(self.example, "invalid"))


if __name__ == "__main__":
    unittest.main()
