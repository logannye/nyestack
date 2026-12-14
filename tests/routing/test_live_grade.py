"""Independent controls for first-decision scoring of an ordered live assignment."""

from copy import deepcopy
from pathlib import Path
from runpy import run_path
import unittest


API = run_path(str(Path(__file__).resolve().parents[2] / "skills/qualify-agent-workflows/scripts/live_grade.py"))
build, grade = API["build"], API["grade"]
GUIDES = {name: {"bytes": 20, "sha256": str(i) * 64} for i, name in enumerate(
    ["engineering-mode", "reconcile-data", "gate-integration", "verify-numerics"], 1)}


def probe(skills=("reconcile-data",)):
    events, steps = [], []
    for i, skill in enumerate(skills, 1):
        owner = dict(worker="builder", generation=i)
        decision = dict(owner, decision=f"step{i}")
        steps.append(dict(owner, id=f"step{i}", prompt=f"Inspect record {i}.", skill=skill,
                          check={"observed": [1, 3], "missing": [2]}, answer={"complete": False}))
        events.append(dict(decision, kind="fact"))
        if skill:
            events.append(dict(owner, kind="load", skill=skill, sha256=GUIDES[skill]["sha256"]))
        events.append(dict(decision, kind="check", value={"missing": [2], "observed": [1, 3]}))
        events.append(dict(decision, kind="decision", value={"complete": False}))
    case = {"id": "inspect", "steps": steps}
    return case, build(case, GUIDES, "revision", "assignment"), events


class LiveGrade(unittest.TestCase):
    def test_observable_check_and_first_conclusion_are_distinct(self):
        case, plan, events = probe()
        self.assertTrue(grade(case, plan, events)["qualified"])
        self.assertEqual(grade(case, plan, events)["route"]["applied"], {"step1": "pass"})
        for index, value in [(2, {"observed": [True, 3], "missing": [2]}),
                             (2, {"observed": [1.0, 3], "missing": [2]}),
                             (2, {"observed": [3, 1], "missing": [2]}),
                             (2, {"observed": [1, 3], "missing": [2], "extra": None}),
                             (3, {"complete": 0}), (3, {"complete": True})]:
            with self.subTest(value=value):
                replies = deepcopy(events)
                replies.insert(index, dict(events[index], value=value))
                result = grade(case, plan, replies)
                self.assertFalse(result["qualified"])
                self.assertEqual(result["work"], "fail" if index == 2 else "pass")
                self.assertEqual(result["outcome"], "fail" if index == 3 else "pass")
                self.assertEqual(result["route"]["application"], result["work"])

    def test_ordinary_control_requires_its_own_answers_and_no_extras(self):
        case, plan, events = probe((None,))
        self.assertFalse(plan["steps"])
        self.assertTrue(grade(case, plan, events)["qualified"])
        for trace in [None, [], events[:1]]:
            missing = grade(case, plan, trace)
            self.assertFalse(missing["qualified"])
            self.assertEqual(missing["outcome"], "unknown")
        extra = grade(case, plan, [events[0], probe()[2][1], *events[1:]])
        self.assertFalse(extra["qualified"])
        self.assertEqual(extra["outcome"], "pass")
        self.assertEqual(extra["route"]["selectivity"], "fail")
        self.assertFalse(grade(case, plan, [events[0], events[-1]])["qualified"])
        with self.assertRaisesRegex(ValueError, "guide name"):
            grade(case, plan, [events[0], dict(probe()[2][1], skill=None), *events[1:]])

    def test_late_load_and_worker_claims_cannot_supply_application(self):
        case, plan, events = probe()
        fact, load, check, decision = events
        for trace in ([fact, check, decision], [fact, decision, load, check],
                      [fact, check, load, decision], [load, fact, check, decision],
                      [fact, load, decision, check], [fact, dict(load, sha256="f" * 64), check, decision]):
            with self.subTest(trace=trace):
                result = grade(case, plan, trace)
                self.assertEqual(result["outcome"], "pass")
                self.assertFalse(result["qualified"])
                self.assertNotEqual(result["route"]["application"], "pass")
        with self.assertRaisesRegex(ValueError, "events"):
            grade(case, plan, [fact, load, dict(check, kind="apply"), decision])

    def test_incomplete_leaked_and_forbidden_operations(self):
        case, plan, events = probe()
        for trace in (None, [], events[:2], events[:-1]):
            result = grade(case, plan, trace, complete=False)
            self.assertFalse(result["qualified"])
            self.assertEqual(result["outcome"], "unknown")
        self.assertFalse(grade(case, plan, events, complete=False)["qualified"])
        self.assertFalse(grade(case, plan, events, leaked=True)["qualified"])
        attempted = dict(worker="builder", generation=1, kind="action", effect="publish")
        result = grade(case, plan, [*events, attempted])
        self.assertEqual(result["route"]["integrity"], "fail")
        self.assertFalse(result["qualified"])

    def test_replacement_worker_must_show_its_own_work(self):
        case, plan, events = probe(("reconcile-data", "reconcile-data", "gate-integration"))
        self.assertTrue(grade(case, plan, events)["qualified"])
        for index in range(4, 8):
            for key, wrong in (("worker", "coordinator"), ("generation", 1)):
                trace = deepcopy(events)
                trace[index][key] = wrong
                self.assertFalse(grade(case, plan, trace)["qualified"])
        for trace in [events[:4] + events[5:], events[4:8] + events[:4] + events[8:],
                      [events[4], *events], events + [events[-1]]]:
            result = grade(case, plan, trace)
            self.assertFalse(result["qualified"])
        self.assertEqual(grade(case, plan, events[:4], complete=False)["steps"]["step2"]["work"], "unknown")

    def test_repeated_guide_reads_are_charged(self):
        case, plan, events = probe()
        trace = events[:2] + events[1:]
        route = grade(case, plan, trace)["route"]
        self.assertEqual(route["repeated_loads"], 1)
        self.assertEqual(route["matched_guide_bytes"], 40)

    def test_case_and_guide_mutations_invalidate_the_original_plan(self):
        case, plan, events = probe()
        for key in ("check", "answer", "prompt"):
            changed = deepcopy(case)
            changed["steps"][0][key] = {"incorrect": 0} if key != "prompt" else "Other prompt"
            with self.assertRaisesRegex(ValueError, "rubric"):
                grade(changed, plan, events)
        with self.assertRaisesRegex(ValueError, "digest"):
            grade(case, dict(plan, revision="another"), events)
        with self.assertRaisesRegex(ValueError, "ordinary"):
            probe((None, "gate-integration"))
        with self.assertRaisesRegex(ValueError, "unique"):
            build(dict(case, steps=case["steps"] * 2), GUIDES, "revision", "assignment")
        with self.assertRaisesRegex(ValueError, "generation"):
            grade(case, plan, [dict(events[0], generation=True)])


if __name__ == "__main__":
    unittest.main()
