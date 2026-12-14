"""Replay temporal opportunities and contrast them with static paths and actual bit changes."""

from itertools import permutations, product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
NAME = "analyze-interaction-networks"
REQUEST = {"recompute": True}


def question(system, possible, source=0, target=2, deadline=3):
    return dict(system=system, claim=dict(source=source, target=target, deadline=deadline, possible=possible))


def contacts(events):
    return dict(version=1, kind="contacts", nodes=3, events=events)


def copy_frontier(schedule):
    # Every agent copies one neighbor, so flipping just site zero traces exact dependence.
    arrivals = [0, None, None, None]
    choices = range(4) if schedule == "random" else [None]
    for history in product(choices, repeat=3):
        bits = [1, 0, 0, 0]
        for tick, selected in enumerate(history, start=1):
            if schedule == "parallel":
                bits = bits[1:] + bits[:1]
            else:
                for i in ([selected] if selected is not None else schedule):
                    bits[i] = bits[(i + 1) % 4]
            for i, value in enumerate(bits):
                if value and (arrivals[i] is None or tick < arrivals[i]):
                    arrivals[i] = tick
    return arrivals


class TemporalPaths(unittest.TestCase):
    def replay(self, problem, expected="verified", evidence=REQUEST, name=NAME):
        with tempfile.TemporaryDirectory() as tmp:
            for key, data in (("problem", problem), ("evidence", evidence)):
                (Path(tmp) / key).write_text(json.dumps(data), encoding="utf-8")
            run = subprocess.run([sys.executable, "-IB", SKILLS / "engineering-mode/scripts/science.py",
                                  name, "problem", "evidence"], cwd=tmp, text=True, capture_output=True, timeout=15)
        self.assertEqual(run.returncode, {"verified": 0, "invalid": 2, "refuted": 1}[expected], run)
        if expected == "invalid":
            self.assertNotIn("Traceback", run.stderr)
            self.assertFalse(run.stdout)
            return run.stderr
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], expected, report)
        return report["details"] if name == NAME else report["checks"]

    def batch(self, cases):
        roster = [dict(id=f"p{i}", skill=NAME, problem=case) for i, case in enumerate(cases)]
        evidence = {entry["id"]: REQUEST for entry in roster}
        reports = self.replay(dict(version=1, checks=roster), evidence=evidence, name="bundle")
        return [reports[entry["id"]]["details"] for entry in roster]

    def test_reversal_wait_tie_and_late_arrival(self):
        example = json.loads((SKILLS / NAME / "examples/problem.json").read_bytes())
        self.assertEqual(self.replay(example)["frontier"], [0, 3, None])
        late = [0, 1, 0, 8]
        for arrival in (1, 2):
            early, forward = [0, 1, 0, arrival], [1, 2, 2, 3]
            for events in ([late, early, forward], [forward, early, late, early]):
                result = self.replay(question(contacts(events), False), "refuted")
                self.assertEqual(result["path"], [early, forward])
                self.assertEqual(result["frontier"], [0, arrival, 3])
                self.assertIsNone(self.replay(question(contacts(events), False, deadline=2))["path"])
        self.assertEqual(self.replay(question(contacts([]), True, target=0, deadline=0))["path"], [])
        self.assertIsNone(self.replay(question(contacts([]), False, deadline=0))["arrival"])

    def test_sparse_clock_and_contact_limits(self):
        events = [[0, 1, 0, 4]] * 4095 + [[1, 2, 10**9 - 1, 10**9]]
        p = question(contacts(events), True, deadline=10**9)
        self.assertEqual(self.replay(p)["path"], [events[0], events[-1]])
        p["claim"]["deadline"] -= 1
        self.assertEqual(self.replay(p, "refuted")["frontier"], [0, 4, None])
        events.append(events[0])
        self.assertIn("system.events", self.replay(p, "invalid"))

    def test_all_subsets_against_direct_walk_enumeration(self):
        available = [[2, 0, 1, 3], [0, 2, 1, 4], [1, 2, 0, 1], [1, 2, 2, 3], [0, 1, 1, 2], [0, 1, 0, 3]]
        questions, expected = [], []
        for present in product((0, 1), repeat=len(available)):
            events = [event for event, keep in zip(available, present) if keep]
            walks = [(0, 0)]
            for node, time in walks:
                walks.extend((v, end) for u, v, start, end in events if u == node and time <= start and end <= 3)
            frontier = [min((t for y, t in walks if y == x), default=None) for x in range(3)]
            questions.append(question(contacts(events), frontier[2] is not None))
            expected.append(frontier)
        for offset in (0, 32):
            results = self.batch(questions[offset:offset + 32])
            self.assertEqual([row["frontier"] for row in results], expected[offset:offset + 32])

    def test_copy_ring_against_all_sweep_orders_and_random_histories(self):
        cases, expected = [], []
        for schedule in ["random", "parallel", *permutations(range(4))]:
            system = dict(version=1, kind="agents", inputs=[[1], [2], [3], [0]], rules=["01"] * 4, schedule=schedule)
            frontier = copy_frontier(schedule)
            expected.append(frontier)
            cases.append(question(system, frontier[2] is not None))
        reports = self.batch(cases)
        self.assertEqual([r["frontier"] for r in reports], expected)
        self.assertEqual(reports[0]["path"], [[0, 3, 1, 1], [3, 2, 2, 1]])
        self.assertEqual(reports[1]["arrival"], 2)
        self.assertIn(None, [r["arrival"] for r in reports])

    def test_overwrite_and_serial_slots(self):
        system = dict(version=1, kind="agents", inputs=[[], [0], [1]], rules=["0", "01", "01"], schedule=[0, 1, 2])
        self.assertEqual(self.replay(question(system, False))["frontier"], [0, None, None])
        system["schedule"] = [1, 2, 0]
        path = self.replay(question(system, True, deadline=1))["path"]
        self.assertEqual(path, [[0, 1, 1, 1], [1, 2, 1, 2]])

    def test_each_two_input_rule_and_bit_order(self):
        cases = []
        for truth in product("01", repeat=4):
            system = dict(version=1, kind="agents", inputs=[[0], [1], [1, 0]],
                          rules=["01", "01", "".join(truth)], schedule="parallel")
            for source, pairs in enumerate([[(0, 1), (2, 3)], [(0, 2), (1, 3)]]):
                active = any(truth[i] != truth[j] for i, j in pairs)
                cases.append(question(system, active, source=source, deadline=1))
        self.assertEqual(len(self.batch(cases)), 32)

    def test_path_can_exist_despite_cancellation(self):
        system = dict(version=1, kind="agents", inputs=[[0], [0], [0], [1, 2]],
                      rules=["01", "01", "01", "0110"], schedule="parallel")
        self.assertEqual(self.replay(question(system, True, target=3))["arrival"], 2)
        for bit in (0, 1):
            self.assertEqual(system["rules"][3][2 * bit + bit], "0")

    def test_invalid_data_even_when_the_answer_is_immediate(self):
        base = question(contacts([]), True, target=0, deadline=0)
        for change, field in [({"events": [[1, 2, 3, 3]]}, "events[0][3]"),
                              ({"events": [[2, 3, 1, 2]]}, "events[0][1]"),
                              ({"nodes": True}, "nodes"), ({"kind": "chain"}, "kind")]:
            self.assertIn(field, self.replay(dict(base, system=dict(base["system"], **change)), "invalid"))
        for key, value in [("deadline", False), ("target", -1), ("possible", 1), ("source", 3)]:
            p = dict(base, claim=dict(base["claim"], **{key: value}))
            self.assertIn(key, self.replay(p, "invalid"))
        for evidence in [{}, {"recompute": 1}, {"recompute": True, "events": []}]:
            self.assertIn("evidence", self.replay(base, "invalid", evidence))


if __name__ == "__main__":
    unittest.main()
