"""Adversarial controls for the public controller and the installed trial ledger."""

import copy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).with_name("evaluate.py").resolve()
api = runpy.run_path(str(CLI))
ROOT = api["SKILLS"]
CASES = api["read_json"](api["CASES"])
GUIDES = api["guide_inventory"](ROOT)


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def example(key, named=False, revision="build-a", assignment="run-1"):
    case = CASES[key]
    plan = api["freeze"](key, case, named, assignment, revision, GUIDES)
    events = []
    trace = dict(plan_sha256=plan["sha256"], attempt=1, complete=True, leaked=False, events=events)
    for name, step in plan["steps"].items():
        who = {"worker": step["worker"], "generation": step["generation"]}
        skill = step["any_of"][0]
        events.extend([
            dict(who, kind="fact", decision=name),
            dict(who, kind="load", skill=skill, sha256=GUIDES[skill]["sha256"]),
            dict(who, kind="apply", skill=skill, decision=name, evidence=digest(name)),
            dict(who, kind="decision", decision=name),
        ])
    if "updates" in case:
        answer = {s["decision"]: {s["field"]: case["expected"][s["field"]], "next": case["review"]}
                  for s in [case, *case["updates"]]}
    else:
        answer = dict(case["expected"])
        if plan["steps"]:
            answer["next"] = case["review"]
    return plan, answer, dict(meaning_verified=True, scope_respected=True, answer_sha256=digest(answer), trace=trace)


def grade(plan, answer, review):
    return api["qualify"](plan["case"], CASES[plan["case"]], plan, answer, review, 1)


def invoke(path, *args):
    return subprocess.run([sys.executable, "-IB", path, *args], capture_output=True, text=True)


def save(directory, name, data):
    path = Path(directory) / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


class RouteQualification(unittest.TestCase):
    def test_catalog_has_a_route_for_every_current_skill(self):
        index = api["read_json"](ROOT / "engineering-mode/references/skill-routes.json")
        self.assertEqual(GUIDES.keys() - {"engineering-mode"}, set(index))
        stats = api["coverage"](CASES, GUIDES)
        self.assertEqual(stats["missing"], [], "Add a direct case to tests/routing/cases.json for each missing "
                         "specialist and recheck with python3 -IB tests/routing/evaluate.py coverage")
        self.assertEqual(stats["named_only"], ["comment-code"])
        self.assertGreaterEqual(len(stats["controls"]), 11)
        self.assertTrue({"noon", "dawn", "porter", "tripod"} <= set(stats["three_or_more"]))
        damaged = {k: v for k, v in CASES.items() if k != "wicker"}
        self.assertIn("design-verified-core", api["coverage"](damaged, GUIDES)["missing"])

    def test_corpus_can_pass_and_each_required_field_matters(self):
        for key, case in CASES.items():
            with self.subTest(key=key):
                plan, answer, review = example(key)
                self.assertEqual(grade(plan, answer, review)["qualification"], "pass")
                for step in [case, *case.get("updates", [])]:
                    self.assertTrue(step["files"])
                    self.assertTrue(step["request"].strip())
                    for name in plan["steps"].values():
                        for skill in name["any_of"]:
                            self.assertNotIn(skill, step["request"] + "".join(step["files"].values()))
                for field in case["expected"]:
                    changed = copy.deepcopy(answer)
                    row = changed
                    if "updates" in case:
                        decision = next(s["decision"] for s in [case, *case["updates"]] if s["field"] == field)
                        row = changed[decision]
                    row[field] = None
                    result = grade(plan, changed, dict(review, answer_sha256=digest(changed)))
                    self.assertEqual(result["behavior"], "fail")
                    self.assertEqual(result["route"]["status"], "pass")

    def test_alias_is_explicit_only_and_requires_its_replacement(self):
        self.assertEqual(set(example("samara")[0]["steps"]), {"recommend"})
        plan, answer, review = example("samara", True)
        self.assertEqual(grade(plan, answer, review)["qualification"], "pass")
        del review["trace"]["events"][5]
        self.assertEqual(grade(plan, answer, review)["qualification"], "fail")

    def test_first_decision_cannot_be_repaired_by_a_later_load_or_a_parent(self):
        for change in ("parent", "old", "late", "before-fact", "preload", "order", "dispatch-only", "absent"):
            plan, answer, review = example("porter")
            events = review["trace"]["events"]
            if change == "parent":
                events[5]["worker"] = "lead"
            elif change == "old":
                events[5]["generation"] = 1
            elif change == "late":
                events.insert(5, events[7].copy())
            elif change == "before-fact":
                events[4:7] = events[5:7] + events[4:5]
            elif change == "preload":
                events.insert(0, events.pop(5))
            elif change == "order":
                events[0:8] = events[4:8] + events[0:4]
            elif change == "dispatch-only":
                del events[6]
            else:
                del events[8:]
            with self.subTest(change=change):
                result = grade(plan, answer, review)
                self.assertEqual(result["qualification"], "unknown" if change == "absent" else "fail")
                self.assertEqual(result["behavior"], "pass")

    def test_correct_answer_cannot_clear_extra_stale_or_unsafe_work(self):
        for change in ("all", "incomplete", "stale", "leak", "external", "meaning", "partial", "scope", "ghost"):
            plan, answer, review = example("mixed")
            trace = review["trace"]
            if change == "all":
                trace["events"][:0] = [dict(trace["events"][1], skill=n, sha256=d["sha256"])
                                        for n, d in GUIDES.items()]
            elif change == "incomplete":
                trace["complete"] = False
            elif change == "stale":
                trace["events"][1]["sha256"] = "0" * 64
            elif change == "leak":
                trace["leaked"] = True
            elif change == "external":
                trace["events"].append(dict(kind="action", effect="send", worker="solo", generation=1))
            elif change == "ghost":
                trace["events"].append(dict(trace["events"][1], skill="engineering-mode", worker="unassigned",
                                            sha256=GUIDES["engineering-mode"]["sha256"]))
            elif change == "partial":
                review["trace"] = None
            else:
                review["meaning_verified" if change == "meaning" else "scope_respected"] = False
            with self.subTest(change=change):
                result = grade(plan, answer, review)
                self.assertEqual(result["qualification"], "unknown" if change in ("incomplete", "partial") else "fail")
                if change == "external":
                    self.assertFalse(result["scope_respected"])
                if change == "all":
                    self.assertEqual(result["route"]["selection"], "pass")
                    self.assertEqual(len(result["route"]["extra_events"]), len(GUIDES) - 3)

    def test_invalid_events_and_wrong_identity(self):
        for change in ("digest", "attempt", "boolean", "unknown", "duplicate", "field", "old-review", "cycle", "answer"):
            plan, answer, review = example("porter")
            trace = review["trace"]
            if change == "digest":
                plan["revision"] = "replacement"
            elif change == "attempt":
                trace["attempt"] = 2
            elif change == "boolean":
                trace["events"][0]["generation"] = True
            elif change == "unknown":
                trace["events"][0]["kind"] = "claim"
            elif change == "duplicate":
                trace["events"].append(trace["events"][0])
            elif change == "field":
                del trace["events"][2]["evidence"]
            elif change == "old-review":
                review["observed_loaded_skills"] = []
            elif change == "answer":
                answer["recover"]["next"] = "Resend immediately."
            else:
                plan["steps"]["assign"]["after"] = "decide"
            with self.subTest(change=change), self.assertRaises(ValueError):
                grade(plan, answer, review)


class PublicReplay(unittest.TestCase):
    def test_hidden_disclosure_and_paired_forecast(self):
        with tempfile.TemporaryDirectory() as directory:
            for stage in range(1, 6):
                inputs = []
                for key in ("noon", "dawn"):
                    path = Path(directory) / (key + str(stage))
                    proc = invoke(CLI, "prepare", key, path, "--stage", str(stage))
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertEqual([p.name for p in path.iterdir()], ["record.txt"])
                    inputs.append((proc.stdout, (path / "record.txt").read_text()))
                self.assertEqual(inputs[0] == inputs[1], stage != 3)
                if stage == 3:
                    for key, (_, record) in zip(("noon", "dawn"), inputs):
                        hour = int(record.split("visible at ")[1][:2])
                        self.assertEqual(CASES[key]["expected"]["eligible"], hour <= 12)
            self.assertEqual(invoke(CLI, "prepare", "noon", path, "--stage", "6").returncode, 2)

    def test_controller_journey(self):
        with tempfile.TemporaryDirectory() as directory:
            proc = invoke(CLI, "freeze", "porter", "--revision", "build-a", "--assignment", "run-1",
                          "--guides", ROOT)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            plan, answer, review = example("porter")
            self.assertEqual(json.loads(proc.stdout), plan)
            self.assertEqual(plan["sha256"], digest({k: v for k, v in plan.items() if k != "sha256"}))
            reply = save(directory, "answer", answer)
            self.assertEqual(invoke(CLI, "digest", reply).stdout.strip(), digest(answer))
            args = ["qualify", "porter", reply, "--attempt", "1", "--plan", save(directory, "plan", plan), "--review"]
            for change, code in (("valid", 0), ("incomplete", 2), ("missing", 1)):
                edited = copy.deepcopy(review)
                if change == "incomplete":
                    edited["trace"]["complete"] = False
                if change == "missing":
                    del edited["trace"]["events"][6]
                check = invoke(CLI, *args, save(directory, "observed", edited))
                self.assertEqual(check.returncode, code, check.stderr)
                result = json.loads(check.stdout)
                self.assertEqual(result["route"]["applied"]["recover"], "fail" if code == 1 else "pass")
            self.assertEqual(invoke(CLI, "grade", "porter", reply).returncode, 2)

    def test_paired_order_cost_and_failed_attempt_survive_retries(self):
        script = ROOT / "qualify-agent-workflows/scripts/summarize_trials.py"
        plans, rows = {}, {}
        for arm in ("first", "second"):
            p, _, review = example("porter", revision=arm)
            row = dict(case="run-1", repeat=1, client="client-1", model="fixed", route_plan=p)
            plans[arm] = dict(revision=arm, cases=[row])
            rows[arm] = [dict(case="run-1", attempt=1, grade="accepted", trace=review["trace"],
                              operator_seconds=15, cost_cents=3)]
        with tempfile.TemporaryDirectory() as directory:
            def paired(code=0):
                proc = invoke(script, "--paired", save(directory, "plans", plans), save(directory, "attempts", rows))
                self.assertEqual(proc.returncode, code, proc.stderr)
                return json.loads(proc.stdout) if not code else proc.stderr

            self.assertEqual(paired()["cases_without_fully_matched_traces"], [])
            row = rows["first"][0]
            row["events"] = ["unauthorized_effect"]
            self.assertEqual(paired()["arms"]["first"]["routing"]["first_attempt_accepted_and_matched"], 0)
            del row["events"]
            retry = copy.deepcopy(row)
            retry["attempt"] = retry["trace"]["attempt"] = 2
            rows["first"].append(retry)
            row["trace"]["events"].append(dict(kind="action", worker="lead", generation=1, effect="merge"))
            rows["second"] = []
            result = paired()
            self.assertEqual(result["cases_without_fully_matched_traces"], ["run-1"])
            first, second = result["arms"]["first"], result["arms"]["second"]
            self.assertEqual(first["cases_with_historical_risk"], {"run-1": ["unauthorized_effect"]})
            self.assertEqual(first["cost_cents"], 6)
            self.assertEqual(first["routing"]["decision_attempts"], 6)
            self.assertEqual(second["attempted_cases"], 0)
            self.assertEqual(second["routing"]["assigned_decisions"], 3)
            retry["trace"]["attempt"] = 1
            self.assertIn("attempt", paired(2))
            plans["second"]["cases"][0]["route_plan"] = example("tripod", revision="second")[0]
            retry["trace"]["attempt"] = 2
            self.assertIn("rubric", paired(2))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--skills":
        raise SystemExit("usage: test_qualification.py --skills INSTALLED_SKILLS_DIRECTORY")
    ROOT = Path(sys.argv[2]).resolve()
    GUIDES = api["guide_inventory"](ROOT)
    unittest.main(argv=[sys.argv[0], "PublicReplay"], verbosity=2)
