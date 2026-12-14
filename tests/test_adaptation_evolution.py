"""Replay ancestry claims and independent covariance controls through the public runner."""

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
NAME = "study-evolutionary-dynamics"


def problem(before, after, parents, between, within):
    system = dict(version=1, kind="ancestry", before=before, after=after, parents=parents)
    return dict(system=system, claim=dict(between=between, within=within))


class Evolution(unittest.TestCase):
    def setUp(self):
        examples = SKILLS / NAME / "examples"
        self.example = json.loads((examples / "problem.json").read_bytes())
        self.evidence = json.loads((examples / "evidence.json").read_bytes())

    def replay(self, query, expected="verified", *, skill=NAME, evidence=None):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "p").write_text(json.dumps(query))
            (path / "e").write_text(json.dumps(self.evidence if evidence is None else evidence))
            response = subprocess.run([sys.executable, "-IB", RUNNER, skill, "p", "e"], cwd=path,
                                      capture_output=True, text=True, timeout=15)
        self.assertEqual(response.returncode, {"verified": 0, "refuted": 1, "unresolved": 1, "invalid": 2}[expected],
                         response.stderr + response.stdout[:500])
        if expected == "invalid":
            self.assertFalse(response.stdout)
            self.assertNotIn("Traceback", response.stderr)
            return response.stderr
        result = json.loads(response.stdout)
        self.assertEqual(result["status"], expected)
        return result["checks"] if skill == "bundle" else result["details"]

    def test_ancestry_changes_the_terms_at_fixed_endpoints(self):
        result = self.replay(self.example)
        self.assertEqual((result["before_mean"], result["parent_mean"], result["after_mean"]), ("5", "4", "1"))
        self.assertEqual((result["between"], result["within"], result["change"]), ("-1", "-3", "-4"))
        self.assertEqual(result["counts"], [0, 2])
        self.assertEqual(result["extinct"], [0])
        self.example["system"]["parents"] = [0, 1]
        changed = self.replay(self.example, "refuted")
        self.assertEqual(set(changed["mismatches"]), {"between", "within"})
        self.assertEqual((changed["between"], changed["within"], changed["change"]), ("0", "-4", "-4"))
        self.example["claim"] = dict(between=0, within=-4)
        self.assertEqual(self.replay(self.example)["extinct"], [])

    def test_pure_replacement_under_independent_fair_draws(self):
        before = [6, 4]
        shifts = []
        for draw in product(range(2), repeat=2):
            copies = [before[i] for i in draw]
            result = self.replay(problem(before, copies, draw, 1 - sum(draw), 0))
            self.assertEqual(result["changed"], [])
            shifts.append(int(result["change"]))
        self.assertEqual(shifts, [1, 0, 0, -1])

    def test_covariance_for_every_binary_ancestry_with_two_parents_and_up_to_three_children(self):
        cases = []
        for m in range(1, 4):
            for z, y, p in product(product((-1, 1), repeat=2), product((-1, 1), repeat=m),
                                   product(range(2), repeat=m)):
                w = [p.count(i) for i in range(2)]
                mean = Fraction(sum(z), 2)
                between = sum((w[i] - Fraction(m, 2)) * (z[i] - mean) for i in range(2)) / m
                total = Fraction(sum(y), m) - mean
                query = problem(z, y, p, str(between), str(total - between))
                cases.append((query, w, str(total)))
        self.assertEqual(len(cases), 336)
        for start in range(0, len(cases), 32):
            batch = cases[start:start + 32]
            checks = [dict(id=f"pair-{j}", skill=NAME, problem=q) for j, (q, _, _) in enumerate(batch)]
            evidence = {c["id"]: self.evidence for c in checks}
            results = self.replay(dict(version=1, checks=checks), skill="bundle", evidence=evidence)
            self.assertEqual(set(results), set(evidence))
            for j, (query, counts, total) in enumerate(batch):
                info = results[f"pair-{j}"]["details"]
                self.assertEqual((info["counts"], info["change"]), (counts, total))
                self.assertEqual({k: info[k] for k in ("between", "within")}, query["claim"])

    def test_opposing_shifts_and_individual_differences_survive_cancellation(self):
        info = self.replay(problem([-1, 1], [0, 0], [1, 1], 1, -1))
        self.assertEqual(info["change"], "0")
        info = self.replay(problem(["1/2"], [0, 1], [0, 0], 0, 0))
        self.assertEqual(info["changed"], [0, 1])

    def test_relabeling_preserves_both_terms_with_extinction_and_different_census_sizes(self):
        first = self.replay(problem([0, 3, 6], [0, 3, 9, 6], [0, 2, 2, 2], "3/2", 0))
        second = self.replay(problem([6, 0, 3], [6, 9, 3, 0], [0, 0, 0, 1], "3/2", 0))
        self.assertEqual((first["counts"], second["counts"]), ([1, 0, 3], [3, 1, 0]))
        self.assertEqual((first["extinct"], second["extinct"]), ([1], [2]))

    def test_population_limit_skew_and_tiny_difference(self):
        query = problem([-10**6, 10**6] * 128, [10**6] * 256, [255] * 256, 10**6, 0)
        self.assertEqual(self.replay(query)["extinct"], list(range(255)))
        den = 10**31
        tiny = problem([1], [f"{den+1}/{den}"], [0], 0, 0)
        self.assertEqual(self.replay(tiny, "refuted")["mismatches"], ["within"])
        tiny["claim"]["within"] = f"2/{2*den}"
        self.assertEqual(self.replay(tiny)["within"], f"1/{den}")

    def test_unresolved_links_keep_endpoints_and_never_mask_invalid_data(self):
        query = problem([1, 2], [1, 2, 3], [None, 0, None], 0, "1/2")
        info = self.replay(query, "unresolved")
        self.assertEqual((info["missing"], info["change"]), ([0, 2], "1/2"))
        self.assertNotIn("extinct", info)
        query["system"]["parents"][1] = -1
        self.assertIn("system.parents[1]", self.replay(query, "invalid"))

    def test_large_exact_report_and_cancelling_neighbor(self):
        traits = [f"1/{10**30+i}" for i in range(11)]
        ids = list(range(len(traits)))
        query = problem(traits, traits, ids, 0, 0)
        self.assertIn("1024", self.replay(query, "unresolved")["reason"])
        paired = traits + ["-" + value for value in traits]
        self.replay(problem(paired, paired, list(range(len(paired))), 0, 0))
        unequal = self.replay(problem(paired, paired, ids * 2, 0, 0), "unresolved")
        self.assertEqual(unequal["change"], "0")

    def test_invalid_surfaces(self):
        for field, value in (("version", True), ("kind", "chain"), ("before", []), ("after", []),
                             ("before", [0] * 257), ("after", ["1/0"]), ("before", [False]), ("before", [10**32]),
                             ("parents", [1]), ("parents", [0, 2]), ("parents", [True, 0])):
            with self.subTest(field=field):
                query = dict(self.example, system=dict(self.example["system"], **{field: value}))
                self.assertIn("system." + field, self.replay(query, "invalid"))
        for claim in (dict(between=0), dict(between=-1, within=-3, change=-4), dict(between=False, within=0)):
            self.assertIn("claim", self.replay(dict(self.example, claim=claim), "invalid"))
        for evidence in ({}, dict(recompute=1), dict(recompute=True, parents=[0, 0])):
            self.assertIn("evidence", self.replay(self.example, "invalid", evidence=evidence))


if __name__ == "__main__":
    unittest.main()
