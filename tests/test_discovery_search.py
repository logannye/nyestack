"""Independent protocol and control checks. Real kernel replay lives in check_discovery.py."""

from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))
import discovery as cli
import discovery_lean as lean
import discovery_search as solver
from engine_io import encode, key


def goal(name):
    return [dict(target=name, head="Eq", context=[], shape="shape " + name)]


def trial(q, replies):
    steps = iter(replies)
    return solver.search(q, goal("A"), lambda _: next(steps))


class Search(unittest.TestCase):
    def test_no_execution_on_malformed_inputs_or_search_advice(self):
        for change in (dict(target=": False := by sorry"), dict(profile="fallback"),
                       dict(providers=[dict(module="../A", source="def a := 3")]),
                       dict(imports=["Mathlib.Order.FixedPoints"]), dict(owners={"N": "X"}),
                       dict(requires=["nyAnswer"]), dict(sketches=[dict(action="skip")]),
                       dict(resume=["run_tac unsafe"]), dict(rules=["A;B"]), dict(witnesses=[1])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                solver.plan(dict(solver.example(), **change))
        q = solver.example()
        with patch("subprocess.Popen", side_effect=AssertionError):
            plan = solver.plan(q)
            self.assertFalse(plan["grants_reuse"])
            for name in cli.EXAMPLES:
                self.assertIsInstance(cli.EXAMPLES[name](), dict)
            q["receiver"]["term"] = "(nyAnswer x y z h k)"
            env = lean.Environment("/absent")
            env.active = True
            with self.assertRaisesRegex(ValueError, "approval"):
                lean.run(q, plan["approval"], env)

    def test_fragments_and_full_depth(self):
        q = solver.example()
        for suffix in (": True := True.intro\nprivate theorem other : True", ": False --", ": True where"):
            for k in ("target", "reject", "term"):
                with self.subTest(k=k, suffix=suffix), self.assertRaises(ValueError):
                    solver.plan(dict(q, receiver=dict(q["receiver"], **{k: suffix})))
            with self.assertRaises(ValueError):
                solver.plan(dict(q, target=suffix))
        q["budget"].update(depth=48, attempts=48)
        q["resume"] = ["skip"] * 47
        t = trial(q, [dict(id=i+1, goals=goal(str(i)), cost=1) for i in range(48)])
        self.assertEqual(len(solver.resume(q, t, 48)["request"]["resume"]), 48)

    def test_pins_and_numeric_types(self):
        q = solver.example()
        initial = solver.plan(q)["approval"]
        for k, top in solver.LIMITS.items():
            for bad in (True, 0, -1, top + 1):
                data = dict(q, budget=dict(q["budget"], **{k: bad}))
                with self.assertRaises(ValueError):
                    solver.plan(data)
            data = dict(q, budget=dict(q["budget"], **{k: top}))
            self.assertNotEqual(solver.plan(data)["approval"], initial)
        q["rules"].append("Nat.le_refl")
        self.assertNotEqual(solver.plan(q)["approval"], initial)

    def test_bounded_restore_and_transitions(self):
        q = dict(solver.example(), rules=[], resume=["skip", "skip"])
        t = trial(q, [dict(id=1, goals=goal("A"), cost=1), dict(id=2, goals=goal("B"), cost=1),
                      dict(error="Type mismatch", cost=3), dict(id=3, goals=[], cost=4)])
        info = solver.inspect(t, q)
        self.assertEqual(info["proof"], ["skip", "skip", "rfl"])
        self.assertEqual(info["total_cost"], 9)
        self.assertEqual(info["first_blocked"], dict(attempt=2, last_completed=["skip", "skip"],
                         goals=goal("B"), action="assumption", reason="unification"))
        proposal = solver.resume(q, t, 1)
        self.assertEqual(proposal["request"]["resume"], q["resume"])
        self.assertEqual(solver.resume(q, t, 0)["request"]["resume"], q["resume"])
        self.assertEqual(proposal["prior_cost"], 9)
        self.assertEqual(proposal["residual"], goal("A"))
        self.assertFalse(proposal["grants_reuse"])
        for pos in (False, -1, 3, 4):
            with self.assertRaises(ValueError):
                solver.resume(q, t, pos)
        for field, value in (("parent", 1), ("limit", 0), ("mode", "direct"), ("action", "rfl"),
                             ("id", True), ("cost", -1), ("goals", [{}])):
            changed = deepcopy(t)
            changed["events"][0][field] = value
            with self.assertRaises(ValueError):
                solver.inspect(changed, q)
        for k, v in (("initial", []), ("proof", None), ("request", "bad"), ("total_cost", True),
                     ("status", "accepted"), ("grants_reuse", True), ("events", t["events"][:-1])):
            with self.assertRaises(ValueError):
                solver.inspect(dict(t, **{k: v}), q)

    def test_ordered_resume_and_charge_caps(self):
        q = dict(solver.example(), resume=["early", "never"])
        t = trial(q, [dict(id=1, goals=[], cost=1)])
        self.assertEqual(t["status"], "resume_blocked")
        self.assertIsNone(solver.inspect(t, q)["proof"])
        q["budget"].update(per_step=1, total=1)
        q["resume"] = []
        for result in (dict(id=1, goals=[]), dict(error="timeout")):
            t = trial(q, [dict(result, cost=1001)])
            self.assertEqual(t["status"], "budget")
            self.assertIsNone(t["proof"])
            self.assertEqual(solver.inspect(t, q)["total_cost"], 1001)
        t = trial(q, [dict(id=1, goals=[], cost=1000)])
        self.assertEqual(t["status"], "candidate")
        self.assertEqual(solver.inspect(t, q)["proof"], ["assumption"])
        t = trial(q, [dict(error="wall timeout", terminal=True, cost=1000)])
        self.assertEqual(t["status"], "interrupted")
        self.assertEqual(solver.inspect(t, q)["first_blocked"]["reason"], "resource")

    def test_abort_log_cannot_erase_charges_or_invent_state_ids(self):
        q = solver.example()
        budget = q["budget"]["per_step"] * 1000
        for event in (dict(error="timeout", terminal=True, cost=0), dict(id=801, goals=[], cost=budget+1)):
            with self.subTest(reply=event), self.assertRaisesRegex(ValueError, "transition"):
                trial(q, [event])

    def test_direct_before_descent(self):
        q = dict(solver.example(), requires=[])
        first = dict(goals=goal("A"), steps=[])
        first["goals"][0]["context"] = [dict(binder="p", prop=True)]
        actions = list(solver.actions(q, first))
        self.assertLess(next(i for i, (mode, code) in enumerate(actions)
                             if mode == "direct" and "grind" in code), actions.index(("unify", "")))

    def test_cold_replay_preserves_actual_costs_and_checks_the_schedule(self):
        q = solver.example()
        q["budget"].update(attempts=1)

        def observation(cost):
            trace = trial(q, [dict(error="type mismatch", cost=cost)])
            return dict(trace=trace, summary=solver.inspect(trace, q), receipt=None, grants_reuse=False)

        a, b = observation(11), observation(12)
        result = cli.compare_replay(q, a, b)
        self.assertFalse(result["exact"])
        self.assertEqual((result["prior_cost"], result["replay_cost"]), (11, 12))
        self.assertTrue(cli.compare_replay(q, a, a)["exact"])
        for key_, value in (("receipt", {}), ("summary", dict(b["summary"], total_cost=17)),
                            ("trace", dict(b["trace"], total_cost=17))):
            with self.subTest(field=key_), self.assertRaises(ValueError):
                cli.compare_replay(q, a, dict(b, **{key_: value}))
        changed = trial(q, [dict(error="invalid syntax", cost=11)])
        with self.assertRaises(ValueError):
            cli.compare_replay(q, a, dict(a, trace=changed, summary=solver.inspect(changed, q)))

    def test_cold_refusal_preserves_only_the_candidate(self):
        q = solver.example()
        t = trial(q, [dict(id=1, goals=[], cost=1)])
        with patch.object(lean, "explore", return_value=t), patch.object(lean, "cold", side_effect=ValueError("owner")):
            with self.assertRaises(lean.ColdRefusal) as caught:
                lean.run(q, solver.plan(q)["approval"], None)
        record = caught.exception.record
        self.assertEqual(record["status"], "held")
        self.assertIsNone(record["receipt"])
        self.assertFalse(record["grants_reuse"])
        self.assertEqual(solver.inspect(record["trace"], q), record["summary"])

    def test_ambient_process_not_used_by_plan_or_readback(self):
        q = solver.example()
        t = trial(q, [dict(id=1, goals=[], cost=3)])
        cases = [
            (["plan"], b'{"schema":1,"schema":2}', 2),
            (["plan"], b'{"schema":NaN}', 2),
            (["plan"], encode(q), 0),
            (["inspect", "--expected", key(t)], encode(dict(request=q, trace=t)), 0),
            (["inspect", "--expected", key(q)], encode(dict(request=q, trace=t)), 2),
            (["search", "--approved", key(t), "--lean", "/not-installed"], encode(q), 2),
        ]
        for args, payload, rc in cases:
            run = subprocess.run([sys.executable, "-IB", SCRIPTS / "discovery.py", *args],
                                 input=payload, timeout=30, capture_output=True)
            self.assertEqual(run.returncode, rc, run.stderr)
            if rc:
                self.assertIn(b"NYE-DISCOVER-01", run.stderr)
                self.assertEqual(run.stdout, b"")


if __name__ == "__main__":
    unittest.main()
