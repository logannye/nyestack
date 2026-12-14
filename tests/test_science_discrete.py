"""Exercise independent SAT, exhaustive counting and continuous optimization at the public CLI."""

import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
SAT = "solve-constraints"
REPLAY = "verify-exhaustive-search"
LP = "certify-optimization"


def example(skill):
    return tuple(json.loads((SKILLS / skill / "examples" / name).read_bytes())
                 for name in ("problem.json", "evidence.json"))


def shard(prefix, count=0):
    return dict(prefix=prefix, count=count)


class DiscreteChecks(unittest.TestCase):
    def invoke(self, skill, problem, evidence, status="verified"):
        with tempfile.TemporaryDirectory() as tmp:
            for name, obj in [("problem", problem), ("evidence", evidence)]:
                (Path(tmp) / name).write_text(json.dumps(obj), encoding="utf-8")
            run = subprocess.run([sys.executable, "-IB", RUNNER, skill, "problem", "evidence"],
                                 cwd=tmp, capture_output=True, text=True, timeout=15)
        if status == "invalid":
            self.assertEqual(run.returncode, 2, run)
            self.assertNotIn("Traceback", run.stderr)
            self.assertTrue(run.stderr)
            self.assertEqual(run.stdout, "")
            return run.stderr
        self.assertEqual(run.returncode, 0 if status == "verified" else 1, run)
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], status, run)
        if skill == "bundle":
            return {key: value["details"] for key, value in report["checks"].items()}
        if status != "verified":
            self.assertTrue(report["details"]["reason"])
        return report["details"]

    def test_triangle_integer_and_fractional_optima_differ(self):
        problem, proof = example(SAT)
        same, shards = example(REPLAY)
        self.assertEqual(same, problem)
        self.assertEqual(self.invoke(SAT, problem, proof)["result"], "unsat")
        self.assertEqual(self.invoke(REPLAY, same, shards)["count"], 0)
        edges = [(0, 1), (1, 2), (0, 2)]
        candidates = [x for x in itertools.product([0, 1], repeat=3)
                      if all(x[i] + x[j] <= 1 for i, j in edges)]
        self.assertEqual(max(map(sum, candidates)), 1)
        witness = dict(assignment=[1, 0, 0])
        one = dict(problem, clauses=problem["clauses"][1::2] + [[1, 2, 3]], claim="sat")
        self.assertEqual(self.invoke(SAT, one, witness)["result"], "sat")
        self.assertEqual(self.invoke(LP, *example(LP))["optimum"], "3/2")

    def test_every_truth_table_on_two_variables(self):
        # Build a clause excluding exactly each forbidden pair. Count directly on the allowed set.
        pairs = list(itertools.product((0, 1), repeat=2))
        cases = []
        evidence = {}
        for mask in range(16):
            allowed = [pair for i, pair in enumerate(pairs) if mask & (1 << i)]
            clauses = [[-j if bit else j for j, bit in enumerate(pair, 1)]
                       for pair in pairs if pair not in allowed]
            problem = dict(variables=2, clauses=clauses, claim="sat" if allowed else "unsat")
            cases.append(dict(id=f"sat{mask}", skill=SAT, problem=problem))
            evidence[f"sat{mask}"] = {"search": True}
            cases.append(dict(id=f"count{mask}", skill=REPLAY, problem=dict(problem, claim=len(allowed))))
            evidence[f"count{mask}"] = dict(shards=[shard(str(i), sum(p[0] == i for p in allowed))
                                                    for i in (1, 0)])
        plan = dict(version=1, checks=cases)
        checked = self.invoke("bundle", plan, evidence)
        for mask in range(16):
            outcome = checked[f"sat{mask}"]
            evidence[f"sat{mask}"] = outcome["certificate"]
            if mask:
                pair = pairs[(mask & -mask).bit_length() - 1]
                self.assertEqual(checked[f"count{mask}"]["assignment"], list(pair))
                self.assertTrue(mask & (1 << pairs.index(tuple(outcome["assignment"]))))
        self.invoke("bundle", plan, evidence)

    def test_resolution_cannot_cancel_two_complements(self):
        problem = dict(variables=2, clauses=[[1, 2], [-1, -2]], claim="unsat")
        self.invoke(SAT, problem, {"resolution": [[1, 2, 1]]}, "unresolved")
        self.invoke(SAT, problem, {"assignment": [0, 0]}, "unresolved")
        self.invoke(SAT, problem, {"assignment": [0, 1]}, "refuted")
        self.invoke(SAT, problem, {"search": True}, "refuted")

    def test_tautological_clause_cannot_refute_itself(self):
        problem = dict(variables=1, clauses=[[1, -1]], claim="unsat")
        self.invoke(SAT, problem, {"resolution": [[1, 1, 1]]}, "unresolved")
        self.invoke(REPLAY, problem, {"shards": [shard("", 2)]}, "refuted")

    def test_resolution_indices_pivots_and_replay(self):
        problem, proof = example(SAT)
        self.invoke(SAT, problem, {"resolution": proof["resolution"][:-1]}, "unresolved")
        self.invoke(SAT, problem, {"resolution": [[1, 4, -2]]}, "unresolved")
        self.invoke(SAT, problem, {"resolution": [[1, 7, 2]]}, "invalid")
        changed = dict(problem, clauses=problem["clauses"][:-1] + [[1, 3]])
        self.invoke(SAT, changed, proof, "unresolved")
        self.invoke(SAT, changed, {"search": True}, "refuted")
        self.invoke(SAT, dict(problem, claim="sat"), proof, "refuted")
        self.invoke(SAT, dict(problem, variables=11), {"search": True}, "unresolved")

    def test_empty_formula_and_empty_clause(self):
        for clauses, count in [([], 1), ([[]], 0)]:
            problem = dict(variables=0, clauses=clauses, claim="sat" if count else "unsat")
            self.invoke(SAT, problem, {"search": True})
            self.invoke(REPLAY, problem, {"shards": [shard("", count)]})

    def test_partition_must_be_exact_even_when_the_total_matches(self):
        problem, proof = example(REPLAY)
        for spans in [[], [shard("1")], [shard("0")], [shard("0"), shard("1"), shard("11")],
                      [shard("0"), shard("0")], [shard("00"), shard("1")]]:
            self.invoke(REPLAY, problem, {"shards": spans}, "unresolved")
        self.invoke(REPLAY, problem, {"shards": proof["shards"][::-1]})
        self.invoke(REPLAY, problem, {"shards": [shard("2")]}, "invalid")

    def test_free_variables_are_counted_and_large_spaces_are_rejected(self):
        problem = dict(variables=18, clauses=[[-1], [18]], claim=1 << 16)
        parts = {"shards": [shard("1"), shard("0", 1 << 16)]}
        self.assertEqual(self.invoke(REPLAY, problem, parts)["assignment"], [0] * 17 + [1])
        self.invoke(REPLAY, dict(problem, variables=19), parts, "invalid")

    def test_partition_recount_rejects_transposed_counts(self):
        problem = dict(variables=3, clauses=[[1], [3]], claim=2)
        evidence = {"shards": [shard("0", 2), shard("1")]}
        self.invoke(REPLAY, problem, evidence, "unresolved")
        direct = {"shards": [shard("0"), shard("1", 2)]}
        observed = self.invoke(REPLAY, dict(problem, claim="unsat"), direct, "refuted")
        self.assertEqual(observed["assignment"], [1, 0, 1])
        self.invoke(REPLAY, problem, direct)
        self.invoke(REPLAY, dict(problem, claim=1), direct, "refuted")

    def test_rejects_noninteger_booleans_and_out_of_range_indices(self):
        for name in (SAT, REPLAY):
            problem, proof = example(name)
            for value in (True, 0, -4):
                self.invoke(name, dict(problem, clauses=[[value]]), proof, "invalid")
        problem, proof = example(REPLAY)
        self.invoke(SAT, problem, {"assignment": [1, False, 1]}, "invalid")
        self.invoke(REPLAY, dict(problem, claim=True), proof, "invalid")

    def test_linear_program_needs_both_exact_bounds(self):
        problem, proof = example(LP)
        self.invoke(LP, problem, dict(proof, x=[0, 0, 0]), "unresolved")
        self.invoke(LP, problem, dict(proof, x=[1, 1, 0]), "unresolved")
        self.invoke(LP, problem, dict(proof, y=[1, 0, "1/2"]), "unresolved")
        self.invoke(LP, problem, dict(proof, y=[-1, 1, 1]), "unresolved")
        self.invoke(LP, dict(problem, b=[0, 1, 1]), proof, "refuted")
        self.invoke(LP, dict(problem, claim={"optimum": "150000000000000001/100000000000000000"}),
                    proof, "refuted")
        self.invoke(LP, problem, dict(proof, x=[1, 1]), "invalid")
        self.invoke(LP, problem, dict(proof, y=[0, 0, "1/0"]), "invalid")

    def test_nonsquare_constraints_and_a_negative_optimum(self):
        problem = dict(A=[[-1, 0]], b=[-1], c=[-2, -1], claim={"optimum": -2})
        self.invoke(LP, problem, dict(x=[1, 0], y=[2]))
        self.invoke(LP, problem, dict(x=[1, -1], y=[2]), "unresolved")
        self.invoke(LP, problem, dict(x=[1, 0], y=[3]), "unresolved")
        self.invoke(LP, problem, dict(x=[1, 0], y=[2], gap=0), "invalid")

    def test_farkas_and_recession_need_strict_sign_and_feasible_origin(self):
        impossible = dict(A=[[1], [-1]], b=[0, -1], c=[0], claim="infeasible")
        self.invoke(LP, impossible, {"y": ["1/3", "1/3"]})
        self.invoke(LP, impossible, {"y": [0, 1]}, "unresolved")
        self.invoke(LP, impossible, {"y": [0, 0]}, "unresolved")
        self.invoke(LP, dict(impossible, b=[1, -1]), {"y": [1, 1]}, "unresolved")
        ray = dict(A=[[-1]], b=[-1], c=[2], claim="unbounded")
        self.invoke(LP, ray, dict(x=[1], direction=[1]))
        self.invoke(LP, ray, dict(x=[0], direction=[1]), "unresolved")
        self.invoke(LP, ray, dict(x=[1], direction=[0]), "unresolved")
        self.invoke(LP, dict(ray, A=[[1]], b=[3]), dict(x=[1], direction=[1]), "unresolved")
