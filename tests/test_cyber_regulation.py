"""Check regulation at the public CLI against direct scheduling and policy enumeration."""

from fractions import Fraction
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
NAME = "verify-regulation"
SEARCH = {"search": True}


def queues():
    return json.loads((SKILLS / NAME / "examples/problem.json").read_bytes())


def scalar_problem():
    system = dict(version=1, kind="linear", A=[["3/2"]], B=[[1]], C=[[1]], K=[[1]], delay=0,
                  state=[2], action=[3], noise=["1/8"], disturbance=["1/4"])
    cases = [{"x": [x], "v": [0]} for x in (-2, 2)]
    return dict(system=system, claim=dict(cases=cases, menu=[[2], [-2]], possible=True))


class RegulationTests(unittest.TestCase):
    def replay(self, problem, status="verified", evidence=SEARCH, name=NAME):
        with tempfile.TemporaryDirectory() as tmp:
            for key, data in (("problem", problem), ("evidence", evidence)):
                (Path(tmp) / key).write_text(json.dumps(data), encoding="utf-8")
            run = subprocess.run([sys.executable, "-IB", SKILLS / "engineering-mode/scripts/science.py",
                                  name, "problem", "evidence"], cwd=tmp, capture_output=True,
                                 text=True, timeout=15)
        self.assertEqual(run.returncode, {"verified": 0, "invalid": 2}.get(status, 1), run)
        if status == "invalid":
            self.assertNotIn("Traceback", run.stderr)
            self.assertTrue(run.stderr)
            self.assertFalse(run.stdout)
            return run.stderr
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], status, report)
        return report["checks"] if name == "bundle" else report["details"]

    def test_all_binary_sensors_for_two_queues(self):
        # Enumerate dispatch tables directly on task counts, independent of the transition encoding.
        loads = [(2, 0), (0, 2), (2, 1), (1, 2)]
        plans, evidence, winners = [], {}, {}
        for bits in product((0, 1), repeat=4):
            tables = [table for table in product((0, 1), repeat=2)
                      if all(a <= 2 - table[b] and c <= 1 + table[b] for (a, c), b in zip(loads, bits))]
            problem = queues()
            problem["system"]["observe"][:4] = bits
            problem["claim"]["possible"] = bool(tables)
            key = "s" + "".join(map(str, bits))
            plans.append(dict(id=key, skill=NAME, problem=problem))
            evidence[key] = SEARCH
            if tables:
                winners[key] = tables
        self.assertEqual(winners, {"s0101": [(0, 1)], "s1010": [(1, 0)]})
        results = self.replay(dict(version=1, checks=plans), evidence=evidence, name="bundle")
        for key, result in results.items():
            details = result["details"]
            self.assertEqual(details["possible"], key in winners)
            if key in winners:
                actions = {r["observation"]: r["action"] for r in details["policy"] if r["remaining"]}
                self.assertEqual((actions[0], actions[1]), winners[key][0])
            else:
                rows = details["obstruction"]
                self.assertEqual(rows[0]["replies"], [3, 3])
                self.assertEqual(rows[1]["unsafe"], 5)

    def test_every_pair_shares_an_action_but_the_triplet_has_none(self):
        system = dict(version=1, kind="finite", observe=[0, 0, 0, 1], initial=[0, 1, 2],
                      safe=[0, 1, 2], next=[[[3 if i == j else i] for j in range(3)] for i in range(4)])
        problem = dict(system=system, claim=dict(horizon=1, possible=True))
        self.assertEqual(self.replay(problem, "refuted")["obstruction"][0]["replies"], [1, 1, 1])
        for pair in combinations(range(3), 2):
            system["initial"] = list(pair)
            self.assertNotIn(self.replay(problem)["policy"][0]["action"], pair)

    def test_remembering_an_earlier_signal_changes_the_decision(self):
        # A prior observation identifies the busy side. A neutral signal follows.
        system = dict(version=1, kind="finite", observe=[0, 1, 2, 2, 3], initial=[0, 1],
                      safe=[0, 1, 2, 3], next=[[[2], [2]], [[3], [3]], [[2], [4]],
                                               [[4], [3]], [[4], [4]]])
        problem = dict(system=system, claim=dict(horizon=2, possible=True))
        rows = self.replay(problem)["policy"]
        self.assertEqual({tuple(r["states"]): r["action"] for r in rows if r["remaining"] == 1},
                         {(2,): 0, (3,): 1})
        # Stale signals no longer suffice when the side can switch without notice.
        system["next"][:2] = [[[2, 3], [2, 3]], [[2, 3], [2, 3]]]
        failure = self.replay(problem, "refuted")["obstruction"]
        self.assertEqual(failure[1]["states"], [2, 3])
        problem["claim"]["horizon"] = 1
        self.replay(problem)

    def test_two_steps_against_full_observation_history_tables(self):
        # At the first decision the only label is 0. At the second there are two possible labels.
        plans, evidence = [], {}
        for labels in product((0, 1), repeat=2):
            for exits in product((0, 1), repeat=2):
                system = dict(version=1, kind="finite", initial=[0], safe=[0, 1, 2, 3],
                              observe=[0, 0, *labels, 1],
                              next=[[[1, 2], [1, 3]], [[0], [4]],
                                    [[0 if a == exits[0] else 4] for a in (0, 1)],
                                    [[0 if a == exits[1] else 4] for a in (0, 1)],
                                    [[4], [4]]])
                # Either exit can be chosen. The exit must require the same final action
                # as the common branch, or be distinguishable at the second observation.
                winning = [(first, second) for first in (0, 1) for second in product((0, 1), repeat=2)
                           if second[0] == 0 and second[labels[first]] == exits[first]]
                problem = dict(system=system, claim=dict(horizon=2, possible=bool(winning)))
                key = f"game{len(plans)}"
                plans.append(dict(id=key, skill=NAME, problem=problem))
                evidence[key] = SEARCH
        self.replay(dict(version=1, checks=plans), evidence=evidence, name="bundle")

    def test_time_zero_and_universal_successors(self):
        system = dict(version=1, kind="finite", observe=[0, 0], initial=[0],
                      safe=[0], next=[[[0, 1]], [[0]]])
        problem = dict(system=system, claim=dict(horizon=0, possible=True))
        self.assertEqual(self.replay(problem)["policy"][0]["remaining"], 0)
        system["initial"].append(1)
        self.assertEqual(self.replay(problem, "refuted")["obstruction"][0]["unsafe"], 1)
        system["initial"] = [0]
        problem["claim"]["horizon"] = 2
        self.replay(problem, "refuted")
        system["next"][0] = [[0]]
        self.replay(problem)

    def test_bounds_on_decisions_and_emitted_strategy(self):
        # Each pair of hidden states records that a 1 arrived a certain number of ticks ago.
        rows = [[[0, 1]], [[0, 1, 2, 3]]]
        for i in range(2, 16, 2):
            rows.extend([[[i + 2, i + 3] if i < 14 else [0, 1]]] * 2)
        system = dict(version=1, kind="finite", observe=[0, 1] * 8, next=rows,
                      initial=[0, 1], safe=list(range(16)))
        problem = dict(system=system, claim=dict(horizon=3, possible=True))
        self.replay(problem)
        for horizon, limit in ((8, "512"), (32, "2048")):
            problem["claim"]["horizon"] = horizon
            answer = self.replay(problem, "unresolved")
            self.assertIn(limit, answer["reason"])
            self.assertNotIn("possible", answer)

    def test_menu_separates_measurement_error_from_process_disturbances(self):
        p = scalar_problem()
        self.assertEqual([g["action"] for g in self.replay(p)["policy"]], [0, 1])
        p["system"]["noise"] = [2]
        p["claim"]["cases"] = [{"x": [-2], "v": [2]}, {"x": [2], "v": [-2]}]
        failure = self.replay(p, "refuted")["obstruction"]
        self.assertEqual(failure["observation"], ["0"])
        self.assertEqual([b["case"] for b in failure["blockers"]], [1, 0])
        # The gain in the same model describes a particular controller. This question allows a menu.
        p["system"]["K"] = [[0]]
        p["claim"]["cases"][0]["v"] = ["199999999/100000000"]
        self.assertEqual(self.replay(p)["policy"][0]["observation"], ["-1/100000000"])

    def test_menu_reconstructs_endpoint_violations_and_accepts_equality(self):
        p = scalar_problem()
        p["claim"]["menu"] = [[1], [-1], [4]]
        failures = self.replay(p, "refuted")["obstruction"]["blockers"]
        self.assertEqual(failures[2], {"action_axis": 0})
        for i in (0, 1):
            bad = failures[i]
            case = p["claim"]["cases"][bad["case"]]
            actual = Fraction(3, 2) * case["x"][0] + p["claim"]["menu"][i][0] + Fraction(bad["w"])
            self.assertEqual(Fraction(bad["next"]), actual)
            self.assertGreater(abs(actual), 2)
        p["system"]["disturbance"] = [0]
        p["system"]["action"] = [1]
        self.replay(p)
        p["system"]["action"] = ["99999999/100000000"]
        p["claim"]["possible"] = False
        self.replay(p)

    def test_invalid_inputs_cannot_shrink_obligations(self):
        problem = queues()
        for bad in ({"search": 1}, {}, dict(search=True, action=0)):
            self.replay(problem, "invalid", bad)
        for bad in ({"possible": 0}, {"horizon": True}, {"horizon": 33}, {"unknown": True}):
            self.replay(dict(problem, claim={**problem["claim"], **bad}), "invalid")
        for bad in ({"initial": []}, {"safe": [1, 1]}, {"observe": [True] * 6},
                    {"next": [[[]]] * 6}, {"next": [[[0]], [[1], [2]]] * 3}):
            self.replay(dict(problem, system={**problem["system"], **bad}), "invalid")
        p = scalar_problem()
        for bad in ({"menu": []}, {"cases": []}, {"menu": [[True]]},
                    {"cases": [{"x": [0], "v": [1]}]}, {"cases": [{"x": [3], "v": [0]}]}):
            self.replay(dict(p, claim={**p["claim"], **bad}), "invalid")
        p["system"]["delay"] = 1
        self.assertIn("delay", self.replay(p, "invalid"))


if __name__ == "__main__":
    unittest.main()
