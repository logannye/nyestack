"""Check reduction choices, invalidation and concurrent read-only planning independently of routing."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from itertools import combinations, product
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile
import unittest

PLANNER = Path(__file__).resolve().parents[1] / "skills/plan-proof-reductions/scripts/plan.py"
frontier = run_path(str(PLANNER))["frontier"]


def task(graph):
    nodes = {n: {"statement": f"prove {n}", "skill": "search-formal-proofs", "via": routes}
             for n, routes in graph.items()}
    return {"version": 1, "target": "root", "context": "0"*64, "nodes": nodes}


def outcome(job, status="candidate", evidence="1"):
    return {"node": job["node"], "ticket": job["ticket"], "using": job["using"],
            "evidence": evidence*64, "disposition": status}


def jobs(report):
    return {row["node"]: row for row in report["jobs"]}


class PlanTests(unittest.TestCase):
    def test_every_leaf_combination_and_failed_join(self):
        plan = task({"root": [["a", "b"], ["c"]], "a": [], "b": [], "c": []})
        leaves = jobs(frontier(plan, []))
        for states in product(("new", "candidate", "blocked"), repeat=3):
            with self.subTest(states=states):
                state = dict(zip("abc", states))
                records = [outcome(leaves[n], s) for n, s in state.items() if s != "new"]
                ready, missing = [], set()
                for group in ("ab", "c"):
                    if all(state[n] == "candidate" for n in group):
                        ready.append(list(group))
                    elif all(state[n] != "blocked" for n in group):
                        missing.update(n for n in group if state[n] == "new")
                for route in ready:
                    report = frontier(plan, records)
                    self.assertEqual(report["state"], "work")
                    self.assertEqual(list(jobs(report)), ["root"])
                    join = report["jobs"][0]
                    self.assertEqual(join["using"], route)
                    candidate = frontier(plan, records + [outcome(join)])
                    self.assertEqual((candidate["state"], candidate["jobs"]), ("review", []))
                    records.append(outcome(join, "blocked"))
                remaining = frontier(plan, records)
                self.assertEqual(remaining["state"], "work" if missing else "stalled")
                self.assertEqual(set(jobs(remaining)), missing)

    def test_diamond_deduplication_and_transitive_invalidation(self):
        plan = task({"root": [["a", "b"]], "a": [["shared"]], "b": [["shared"]], "shared": []})
        initial = frontier(plan, [])
        self.assertEqual([j["node"] for j in initial["jobs"]], ["shared"])
        leaf = outcome(initial["jobs"][0])
        left, right = [outcome(j) for j in frontier(plan, [leaf])["jobs"]]
        rows = [left, leaf, right]
        report = frontier(plan, rows)
        self.assertEqual(report, frontier(plan, rows[::-1]))
        root = outcome(report["jobs"][0])
        revised = dict(leaf, evidence="2"*64)
        with self.assertRaisesRegex(ValueError, "stale"):
            frontier(plan, [left, revised])
        # Reissue both intermediates with identical output bytes but different premise tickets.
        children = [outcome(j) for j in frontier(plan, [revised])["jobs"]]
        with self.assertRaisesRegex(ValueError, "root: stale"):
            frontier(plan, [revised, *children, root])
        with self.assertRaisesRegex(ValueError, "unavailable"):
            frontier(plan, [left, right, root])
        with self.assertRaisesRegex(ValueError, "stale"):
            frontier(dict(plan, context="a"*64), rows)
        self.assertEqual(frontier(plan, [*rows, root])["state"], "review")

    def test_alternatives_can_be_reused_only_when_unaffected(self):
        plan = task({"root": [["a"], ["b"]], "a": [], "b": []})
        first = frontier(plan, [])
        a, b = [outcome(j) for j in first["jobs"]]
        left = outcome(frontier(plan, [a])["jobs"][0])
        right = outcome(frontier(plan, [b])["jobs"][0])
        with self.assertRaisesRegex(ValueError, "competing"):
            frontier(plan, [b, a, right, left])
        for key in ("statement", "skill"):
            changed = deepcopy(plan)
            changed["nodes"]["b"][key] = "new"
            self.assertEqual(frontier(changed, [a, left])["state"], "review")
            self.assertNotEqual(frontier(changed, [])["plan_sha256"], first["plan_sha256"])
            with self.assertRaisesRegex(ValueError, "b: stale"):
                frontier(changed, [b])
        switched = frontier(plan, [a, b, dict(left, disposition="blocked")])
        self.assertEqual(outcome(switched["jobs"][0]), right)
        self.assertEqual(len(switched["blocked"]), 1)

    def test_no_silent_plan_or_evidence_repairs(self):
        invalid = [
            ({"root": [[]]}, "empty alternative"),
            ({"root": [["a"]]}, "missing premise"),
            ({"root": [["a"]], "a": [["root"]]}, "circular"),
            ({"root": [], "orphan": []}, "unused"),
            ({"root": [["a", "a"]], "a": []}, "repeated"),
            ({"root": [["a", "b"], ["b", "a"]], "a": [], "b": []}, "repeated"),
            ({"root": [], "../": []}, "expected"),
        ]
        for graph, message in invalid:
            with self.assertRaisesRegex(ValueError, message):
                frontier(task(graph), [])
        simple = task({"root": []})
        row = outcome(frontier(simple, [])["jobs"][0])
        for edit in ({"evidence": "N/A"}, {"using": ["root"]}, {"authority": True},
                     {"node": "missing"}, {"ticket": None}, {"disposition": "verified"}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                frontier(simple, [dict(row, **edit)])
        for edit in ({"version": True}, {"context": "xx"}, {"nodes": {}}, {"target": "missing"}):
            with self.assertRaises(ValueError):
                frontier(dict(simple, **edit), [])
        for lanes in (0, 10001, True):
            with self.assertRaisesRegex(ValueError, "lanes"):
                frontier(simple, [], lanes)
        too_many = task({"root": [list(pair) for pair in combinations([f"n{i}" for i in range(317)], 2)],
                         **{f"n{i}": [] for i in range(317)}})
        with self.assertRaisesRegex(ValueError, "premise references"):
            frontier(too_many, [])

    def test_many_ready_routes_issue_one_join(self):
        names = [f"n{i:02}" for i in range(60)]
        plan = task({"root": [list(pair) for pair in combinations(names, 2)], **dict.fromkeys(names, [])})
        returns = [outcome(j) for j in frontier(plan, [], 1000)["jobs"]]
        self.assertEqual(len(returns), 60)
        report = frontier(plan, returns, 1000)
        self.assertEqual([j["using"] for j in report["jobs"]], [["n00", "n01"]])
        returns.append(outcome(report["jobs"][0], "blocked"))
        self.assertEqual([j["using"] for j in frontier(plan, returns)["jobs"]], [["n00", "n02"]])

    def test_partition_for_5000_goals_is_stable_across_partial_returns(self):
        names = [f"n{i:04}" for i in range(5000)]
        plan = task({"root": [names], **dict.fromkeys(names, [])})
        original = frontier(plan, [], 97)["jobs"]
        self.assertEqual([j["node"] for j in original], names)
        self.assertEqual(len({j["ticket"] for j in original}), len(names))
        self.assertEqual({j["lane"] for j in original}, set(range(97)))
        self.assertEqual([dict(j, lane=0) for j in original], frontier(plan, [])["jobs"])
        completed = [outcome(j) for j in original[::2]]
        self.assertEqual(frontier(plan, completed, 97)["jobs"], original[1::2])
        self.assertEqual(frontier(plan, completed[::-1], 97)["jobs"], original[1::2])
        complete = frontier(plan, [outcome(j) for j in original])
        self.assertEqual(complete["jobs"][0]["using"], names)

    def test_independent_readers_same_immutable_snapshot(self):
        names = [f"n{i}" for i in range(128)]
        plan = task({"root": [names], **dict.fromkeys(names, [])})
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "plan.json"
            path.write_text(json.dumps(plan))
            data = path.read_bytes()

            def read(_):
                return subprocess.check_output([sys.executable, "-IB", PLANNER, path, "--lanes", "8"],
                                               cwd=root, timeout=20)

            with ThreadPoolExecutor(max_workers=8) as pool:
                results = list(pool.map(read, range(8)))
            self.assertEqual(len(set(results)), 1)
            self.assertEqual(json.loads(results[0]), frontier(plan, [], 8))
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(list(Path(root).iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
