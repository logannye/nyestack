"""Check indefinite safety by enumerating stationary policies and replaying certificates."""

from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
NAME = "verify-system-viability"


def reach(start, choices):
    seen = {start}
    todo = [start]
    while todo:
        for y in choices[todo.pop()]:
            if y not in seen:
                seen.add(y)
                todo.append(y)
    return seen


def game(menus, initial, safe, possible):
    rows = [[dict(action=i, successors=list(choice)) for i, choice in enumerate(row)] for row in menus]
    system = dict(version=1, kind="game", rows=rows, observe=list(range(len(rows))))
    return dict(system=system, claim=dict(initial=initial, safe=safe, possible=possible))


class Viability(unittest.TestCase):
    def setUp(self):
        d = SKILLS / NAME / "examples"
        self.case = json.loads((d / "problem.json").read_bytes())
        self.request = json.loads((d / "evidence.json").read_bytes())

    def run_check(self, p, verdict="verified", batch=False):
        with tempfile.TemporaryDirectory() as wd:
            request = {entry["id"]: self.request for entry in p["checks"]} if batch else self.request
            for name, obj in (("problem", p), ("request", request)):
                (Path(wd) / name).write_text(json.dumps(obj))
            result = subprocess.run([sys.executable, "-IB", RUNNER, "bundle" if batch else NAME, "problem", "request"],
                                    capture_output=True, cwd=wd, timeout=15, text=True)
        self.assertEqual(result.returncode, {"verified": 0, "invalid": 2}.get(verdict, 1), result)
        if verdict == "invalid":
            self.assertFalse(result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], verdict)
        return report["checks" if batch else "details"]

    def test_every_two_action_pair_with_a_sink(self):
        # Four possible reply sets per option. Test every combination at both safe states.
        pending = []
        for i, (a, b, c, d) in enumerate(product(((0,), (1,), (0, 1), (1, 2)), repeat=4)):
            menus = [[a, b], [c, d], [(2,)]]
            good = [x for x in (0, 1) if any(2 not in reach(x, policy) for policy in product(*menus))]
            p = game(menus, [0, 1], [0, 1], len(good) == 2)
            pending.append((dict(id=f"g{i}", skill=NAME, problem=p), good, menus))
        for offset in range(0, len(pending), 32):
            group = pending[offset:offset + 32]
            data = self.run_check(dict(version=1, checks=[item[0] for item in group]), batch=True)
            for entry, good, menus in group:
                details = data[entry["id"]]["details"]
                self.assertEqual(details["kernel"], good, entry)
                ranks = details["ranks"]
                self.assertEqual(ranks[2], 0)
                for x in (0, 1):
                    if x in good:
                        self.assertIsNone(ranks[x])
                        self.assertTrue(set(menus[x][details["policy"][x]]) <= set(good))
                    else:
                        self.assertIsNone(details["policy"][x])
                        replies = details["replies"][x]
                        self.assertEqual(sorted(r["action"] for r in replies), [0, 1])
                        for reply in replies:
                            y = reply["successor"]
                            self.assertIn(y, menus[x][reply["action"]])
                            self.assertLess(ranks[y], ranks[x])

    def test_safe_for_32_steps_but_lost_at_33(self):
        p = game([[((x + 1) % 34,)] for x in range(34)], [0], list(range(33)), False)
        result = self.run_check(p)
        self.assertEqual(result["ranks"], list(reversed(range(34))))
        self.assertEqual(result["kernel"], [])
        p["claim"]["possible"] = True
        self.assertEqual(self.run_check(p, "refuted")["excluded_initial"], [0])
        p["system"]["rows"][32].append(dict(action=7, successors=[0]))
        self.assertEqual(self.run_check(p)["policy"][32], 7)

    def test_visibility_and_frozen_action(self):
        p = game([[(0,), (2,)], [(2,), (1,)], [(2,), (2,)]], [0, 1], [0, 1], True)
        self.assertEqual(self.run_check(p)["policy"], [0, 1, None])
        p["system"]["observe"] = [1, 1, 2]
        self.assertIn("Observation", self.run_check(p, "unresolved")["reason"])
        p["claim"]["action"] = 0
        self.assertEqual(self.run_check(p, "refuted")["excluded_initial"], [1])

    def test_rare_replies_and_positive_support(self):
        def row(w):
            return [dict(action=5, weights=w, reward=0)]
        s = dict(version=1, kind="chain", rows=[row([999999, 1]), row([0, 1000000])],
                 labels=[0, 0], scale=1000000)
        p = dict(system=s, claim=dict(initial=[0], safe=[0], possible=True))
        self.assertEqual(self.run_check(p, "refuted")["replies"][0], [dict(action=5, successor=1)])
        s["rows"][0] = row([1000000, 0])
        self.assertEqual(self.run_check(p)["kernel"], [0])

    def test_timing_in_agent_system(self):
        s = dict(version=1, kind="agents", inputs=[[1], [0]], rules=["01", "01"], schedule="parallel")
        p = dict(system=s, claim=dict(initial=[1], safe=[1, 2], possible=True))
        self.assertEqual(self.run_check(p)["kernel"], [1, 2])
        s["schedule"] = "random"
        self.assertEqual(self.run_check(p, "refuted")["kernel"], [])

    def test_partial_or_invalid_games(self):
        self.assertEqual(self.run_check(self.case)["kernel"], [0])
        p = self.case
        for field, bad in (("safe", [True]), ("initial", []), ("possible", 1), ("initial", [1, 1]), ("action", 1)):
            query = dict(p, claim=dict(p["claim"], **{field: bad}))
            self.assertIn("claim." + field, self.run_check(query, "invalid"))
        for bad in ([], [2, 2], [4], [True]):
            p["system"]["rows"][0][0]["successors"] = bad
            self.assertIn("successors", self.run_check(p, "invalid"))
        p["system"]["rows"][0] = []
        self.assertIn("rows[0]", self.run_check(p, "invalid"))

    def test_already_failed_and_unrestricted(self):
        p = game([[(0,)]], [0], [], False)
        self.assertEqual(self.run_check(p)["ranks"], [0])
        p["claim"].update(safe=[0], possible=True)
        self.assertEqual(self.run_check(p)["policy"], [0])
        self.request["recompute"] = 1
        self.assertIn("evidence.recompute", self.run_check(p, "invalid"))


if __name__ == "__main__":
    unittest.main()
