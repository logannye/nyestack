"""Independent trajectory counts for the installed collective probability interface."""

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
NAME = "analyze-collective-dynamics"
EXAMPLES = SKILLS / NAME / "examples"
EVENTS = ("hit", "endpoint", "persist")


def ring(**changes):
    problem = json.loads((EXAMPLES / "problem.json").read_bytes())
    problem["claim"].update(changes)
    return problem


def chain(rows, **changes):
    system = {"kind": "chain", "version": 1, "labels": [0] * len(rows),
              "scale": sum(rows[0]), "rows": [[{"action": 0, "weights": row, "reward": 0}] for row in rows]}
    claim = dict(initial=0, targets=[1], action=0, event="hit", horizon=2, probability=1)
    claim.update(changes)
    return {"system": system, "claim": claim}


def enumerate_paths(rows, start, targets, horizon):
    counts = dict.fromkeys(EVENTS, 0)
    for path in product(range(len(rows)), repeat=horizon):
        states = (start,) + path
        inside = [s in targets for s in states]
        weight = 1
        for a, b in zip(states, path):
            weight *= rows[a][b]
        if any(inside):
            counts["hit"] += weight
            if all(inside[inside.index(True):]):
                counts["persist"] += weight
        if inside[-1]:
            counts["endpoint"] += weight
    return {event: str(Fraction(n, sum(rows[0]) ** horizon)) for event, n in counts.items()}


class CollectiveTests(unittest.TestCase):
    def replay(self, problem, status="verified", evidence=None, skill=NAME):
        if evidence is None:
            evidence = json.loads((EXAMPLES / "evidence.json").read_bytes())
        with tempfile.TemporaryDirectory() as wd:
            for path, value in (("input", problem), ("proof", evidence)):
                (Path(wd) / path).write_text(json.dumps(value), encoding="utf-8")
            proc = subprocess.run([sys.executable, "-IB", RUNNER, skill, "input", "proof"],
                                  cwd=wd, capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, {"verified": 0, "invalid": 2}.get(status, 1), proc)
        if status == "invalid":
            self.assertTrue(proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertEqual(proc.stdout, "")
            return proc.stderr
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], status, result)
        if skill == "bundle":
            return result["checks"]
        if status != "verified":
            self.assertTrue(result["details"]["reason"])
        return result["details"]

    def test_all_ring_states_and_permitted_schedules(self):
        checks, evidence, expected = [], {}, {}
        for initial in range(16):
            hits = 0
            for i, j in product(range(4), repeat=2):
                x = list(f"{initial:04b}")
                for site in (i, j):
                    x[site] = x[(site + 1) % 4]
                hits += len(set(x)) == 1
            key = f"state-{initial}"
            expected[key] = str(Fraction(hits, 16))
            checks.append(dict(id=key, skill=NAME, problem=ring(initial=initial, probability=expected[key])))
            evidence[key] = {"recompute": True}
        results = self.replay(dict(version=1, checks=checks), evidence=evidence, skill="bundle")
        for key, value in expected.items():
            for event in EVENTS:
                self.assertEqual(results[key]["details"][event], value)
        self.assertEqual(self.replay(ring())["hit"], "1/8")
        self.assertEqual(self.replay(ring(initial=10), "refuted")["hit"], "1/4")
        p = ring()
        p["system"]["schedule"] = "parallel"
        self.assertEqual(self.replay(p, "refuted")["hit"], "0")

    def test_serial_sweep_observes_only_boundaries(self):
        # From 1100, reverse copying toward site 2 erases both ones before a zero can change.
        p = ring(horizon=1, targets=[0], probability=1)
        p["system"]["schedule"] = [1, 0, 3, 2]
        self.replay(p)
        p["claim"]["targets"] = [8]  # Intermediate 1000 is absent at both tick boundaries.
        self.assertEqual(self.replay(p, "refuted")["hit"], "0")
        p["claim"]["targets"] = [0]
        p["system"]["schedule"] = [0, 1, 2, 3]
        self.assertEqual(self.replay(p, "refuted")["hit"], "0")

    def test_maximum_explicit_state_index(self):
        rows = [[0] * 256 for _ in range(256)]
        for i, weights in enumerate(rows):
            weights[(i + 1) % 256] = 1
        self.replay(chain(rows, initial=254, targets=[255], event="hit"))
        self.replay(chain(rows, initial=255, targets=[1], event="endpoint"))

    def test_wrong_unanimity_and_correct_minority(self):
        self.replay(ring(initial=0, probability=1))
        self.replay(ring(initial=0, targets=[15], probability=0))
        self.replay(ring(targets=[15], probability="1/16"))
        # One agent starts with 1. Only updating this agent erases the answer in a single tick.
        p = ring(initial=1, targets=list(range(1, 16)), horizon=1, event="endpoint", probability="3/4")
        d = self.replay(p)
        self.assertEqual([d[k] for k in EVENTS], ["1", "3/4", "3/4"])

    def test_hit_then_exit_and_reentry(self):
        toggle = [[0, 1], [1, 0]]
        hit = self.replay(chain(toggle))
        self.assertEqual([hit[k] for k in EVENTS], ["1", "0", "0"])
        back = chain(toggle, horizon=3, event="endpoint")
        self.assertEqual(self.replay(back)["persist"], "0")
        back["claim"]["event"] = "persist"
        self.assertEqual(self.replay(back, "refuted")["probability"], "0")
        self.replay(chain(toggle, event="persist", horizon=1))
        self.replay(chain(toggle, event="persist", targets=[1, 0], horizon=3))
        for start in (0, 1):
            zero = self.replay(chain(toggle, initial=start, horizon=0, probability=start))
            self.assertEqual([zero[k] for k in EVENTS], [str(start)] * 3)

    def test_weighted_paths_across_all_nonempty_target_sets(self):
        rows = [[2, 1, 0], [1, 0, 2], [1, 1, 1]]
        checks, evidence, expected = [], {}, {}
        for start, bits in product(range(3), range(1, 8)):
            targets = [i for i in range(3) if bits & (1 << i)]
            key = f"case-{start}-{bits}"
            expected[key] = enumerate_paths(rows, start, targets, 4)
            event = EVENTS[bits % 3]
            p = chain(rows, initial=start, targets=targets, event=event,
                      horizon=4, probability=expected[key][event])
            checks.append(dict(id=key, skill=NAME, problem=p))
            evidence[key] = {"recompute": True}
        results = self.replay(dict(version=1, checks=checks), evidence=evidence, skill="bundle")
        for key, values in expected.items():
            actual = results[key]["details"]
            self.assertEqual({k: actual[k] for k in EVENTS}, values)

    def test_action_identity_and_totality(self):
        p = chain([[1, 0], [0, 1]], action=7)
        for row in p["system"]["rows"]:
            row.insert(0, dict(action=7, weights=[0, 1], reward=-1))
        self.replay(p)
        p["system"]["rows"][0].reverse()
        self.replay(p)
        p["claim"]["action"] = 0
        self.assertEqual(self.replay(p, "refuted")["hit"], "0")
        p["system"]["rows"][1].pop()
        self.assertIn("state 1", self.replay(p, "invalid"))

    def test_exact_thresholds_and_large_denominators(self):
        self.replay(ring(probability={"min": "1/8", "max": "2/16"}))
        for sign in (-1, 1):
            nearby = str(Fraction(1, 8) + Fraction(sign, 10**30))
            self.assertEqual(self.replay(ring(probability=nearby), "refuted")["probability"], "1/8")
        p = chain([[1, 999999], [0, 1000000]], horizon=128, probability={"min": "99/100", "max": 1})
        self.assertEqual(Fraction(self.replay(p)["hit"]), 1 - Fraction(1, 10**768))

    def test_work_budget(self):
        def dense(n):
            return chain([[1] * n] * n, event="endpoint", horizon=128, probability=f"1/{n}")
        self.assertEqual(self.replay(dense(64))["probability"], "1/64")
        self.assertIn("edge steps", self.replay(dense(65), "unresolved")["reason"])

    def test_input_and_replay_guards(self):
        for key, bad in [("initial", True), ("initial", 16), ("targets", []), ("targets", [0, 0]),
                         ("targets", [False]), ("targets", [-1]), ("action", False), ("event", []),
                         ("event", "survive"), ("horizon", True), ("horizon", 129), ("horizon", -1),
                         ("probability", True), ("probability", "-1/8"), ("probability", "8/7"),
                         ("probability", {"min": 1, "max": 0}), ("probability", {"min": 0}),
                         ("probability", {"min": 0, "max": "1/0"}), ("anything", 0)]:
            with self.subTest(key=key, bad=bad):
                self.assertIn("claim", self.replay(ring(**{key: bad}), "invalid"))
        for value in ({}, {"recompute": 1}, {"recompute": False}, {"recompute": True, "probability": "1/4"}):
            self.assertIn("evidence", self.replay(ring(), "invalid", evidence=value))


if __name__ == "__main__":
    unittest.main()
