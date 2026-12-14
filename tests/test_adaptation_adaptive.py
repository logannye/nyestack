"""Exercise the public joint-state checker against a fixed-horizon powers oracle."""

from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
NAME = "study-adaptive-systems"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"


def ring(n):
    rows = [[(e + 1) % n, 1 - p, 0, 0] for e in range(n) for p in range(2)]
    return dict(version=1, kind="adaptive", shape=[n, 2, 1, 1], initial=[0] * 4, next=rows)


class Adaptive(unittest.TestCase):
    def setUp(self):
        examples = SKILLS / NAME / "examples"
        self.problem = json.loads((examples / "problem.json").read_bytes())
        self.evidence = json.loads((examples / "evidence.json").read_bytes())

    def replay(self, problem, status="verified", batch=False):
        request = {x["id"]: self.evidence for x in problem["checks"]} if batch else self.evidence
        with tempfile.TemporaryDirectory() as wd:
            for path, data in (("problem", problem), ("request", request)):
                (Path(wd) / path).write_text(json.dumps(data))
            proc = subprocess.run([sys.executable, "-IB", RUNNER, "bundle" if batch else NAME, "problem", "request"],
                                  cwd=wd, capture_output=True, timeout=15, text=True)
        self.assertEqual(proc.returncode, {"verified": 0, "invalid": 2}.get(status, 1), proc)
        if status == "invalid":
            self.assertEqual(proc.stdout, "")
            self.assertNotIn("Traceback", proc.stderr)
            return proc.stderr
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], status)
        return result["checks" if batch else "details"]

    def test_all_four_state_maps(self):
        states = [[e, p, 0, 0] for e, p in product(range(2), repeat=2)]
        pending = []
        for i, rule in enumerate(product(range(4), repeat=4)):
            # At tick four every orbit is on a cycle. Look for its smallest return time.
            path = [0]
            for _ in range(8):
                path.append(rule[path[-1]])
            period = next(k for k in range(1, 5) if path[4 + k] == path[4])
            entry = next(k for k in range(4) if path[k] == path[k + period])
            system = dict(ring(2), next=[states[s] for s in rule])
            problem = dict(system=system, claim=dict(period=period))
            expected = [states[s] for s in path[:entry + period]]
            pending.append((dict(id=f"a{i}", skill=NAME, problem=problem), expected, entry))
        for offset in range(0, 256, 32):
            batch = pending[offset:offset + 32]
            data = self.replay(dict(version=1, checks=[x[0] for x in batch]), batch=True)
            for query, path, entry in batch:
                run = data[query["id"]]["details"]
                self.assertEqual(run["prefix"], path[:entry], query)
                self.assertEqual(run["cycle"], path[entry:], query)
                self.assertEqual(run["period"], len(path) - entry, query)

    def test_distinct_controls_and_environment_invariant(self):
        result = self.replay(self.problem)
        self.assertEqual(result["cycle"], [[0, 0, 0, 0], [0, 1, 0, 1]])
        self.assertEqual(result["frozen_policy"]["cycle"], [[0, 0, 0, 1], [1, 0, 0, 0]])
        self.assertEqual(result["frozen_topology"]["cycle"], [[0, 1, 0, 0], [1, 0, 0, 0]])
        self.problem["claim"] = {"safe": [0]}
        run = self.replay(self.problem)
        self.assertIsNone(run["first_exit"])
        self.assertEqual([run[key]["first_exit"] for key in ("frozen_policy", "frozen_topology")], [2, 2])
        self.problem["system"]["initial"][0] = 1
        self.assertEqual(self.replay(self.problem, "refuted")["first_exit"], 0)
        self.problem["system"]["initial"][0] = 0
        self.problem["system"]["next"][0][3] = 0
        self.assertEqual(self.replay(self.problem, "refuted")["first_exit"], 2)

    def test_unreachable_switch_and_clock_phase(self):
        self.problem["claim"] = dict(force=[0, 1, 1], realizable=True)
        run = self.replay(self.problem, "refuted")
        self.assertFalse(run["realizable"])
        self.assertEqual(run["forced"]["first_mismatch"], dict(tick=2, proposed=0, forced=1))
        self.assertEqual(run["forced"]["cycle"][3], [1, 0, 0, 1])
        self.assertEqual(run["forced"]["period"], 6)
        self.problem["claim"]["realizable"] = False
        self.replay(self.problem)
        self.problem["claim"] = dict(force=[0, 1] * 3, realizable=True)
        result = self.replay(self.problem)
        self.assertEqual(result["period"], 2)
        self.assertEqual(result["forced"]["period"], 6)

    def test_closing_edge_and_work_limit(self):
        system = ring(33)
        query = dict(system=system, claim=dict(force=[0, 1] * 16, realizable=True))
        self.assertEqual(len(self.replay(query, "unresolved")["forced"]["trace"]), 1024)
        query["claim"]["force"] = [0, 1]
        self.assertEqual(self.replay(query)["forced"]["period"], 66)
        system["next"][-1][1] = 1
        result = self.replay(query, "refuted")
        self.assertEqual(result["forced"]["first_mismatch"]["tick"], 66)
        query["claim"]["force"] *= 16
        self.assertFalse(self.replay(query, "refuted")["realizable"])

    def test_hidden_memory_and_full_period(self):
        for shape in ([4, 2, 1, 1], [4, 8, 1, 1], [2, 2, 2, 2], [1, 1, 1024, 1]):
            states = list(product(*(range(n) for n in shape)))
            system = dict(version=1, kind="adaptive", shape=shape, initial=states[-1], next=states[1:] + states[:1])
            query = dict(system=system, claim=dict(period=len(states)))
            self.assertEqual(self.replay(query)["cycle"], [list(s) for s in states[-1:] + states[:-1]])
            query["claim"]["period"] = 1
            self.assertEqual(self.replay(query, "refuted")["period"], len(states))

    def test_bad_inputs_even_off_orbit(self):
        p = self.problem
        s = p["system"]
        for field, value in (("kind", "game"), ("version", True), ("shape", [2, 2, 1, 257]),
                             ("shape", [2, 2, False, 2]), ("initial", [0, 2, 0, 0]),
                             ("next", s["next"][:-1]), ("next", s["next"][:-1] + [[0, 0, 1, 0]])):
            bad = dict(p, system=dict(s, **{field: value}))
            self.assertIn("system." + field, self.replay(bad, "invalid"))
        for claim in (None, {"period": True}, {"period": 0}, {"period": 2, "safe": [1]},
                      {"safe": [0, 0]}, {"force": [0], "realizable": 1}, {"force": [1], "realizable": False},
                      {"force": [0, 2], "realizable": True}):
            self.assertIn("claim", self.replay(dict(p, claim=claim), "invalid"))
        for self.evidence in ({}, {"recompute": 1}, {"recompute": True, "period": 2}):
            self.assertIn("evidence", self.replay(p, "invalid"))


if __name__ == "__main__":
    unittest.main()
