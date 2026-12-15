"""System One requirements must survive ranking limits, hidden providers and delegated delivery."""

import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
if len(sys.argv) == 3 and sys.argv[1] == "--skills":
    SKILLS = Path(sys.argv[2]).resolve()
SCRIPTS = SKILLS / "engineering-mode/scripts"
ROUTE = run_path(str(SCRIPTS / "route.py"))
DATA, REV = ROUTE["REG"]["load"]()
ENTRY = "build-with-system-one"
CORE = {ENTRY, "verify-contracts"}
VECTOR = CORE | {"prepare-system-one-evidence", "compose-system-one-workflows", "validate-system-one-signals"}
JEV = VECTOR | {"design-system-one-questions", "integrate-jev-api", "evaluate-system-one-decisions"}


class SystemOne(unittest.TestCase):
    def required(self, query="", **kwargs):
        route = ROUTE["plan"](DATA, REV, query, limit=0, **kwargs)
        self.assertEqual(route["unapplied_facts"], [])
        self.assertEqual(route["gate_args"][1::2], route["required"])
        if set(route["required"]) & (JEV - {"verify-contracts"}):
            self.assertEqual(next(name for name in route["required"] if name in JEV), ENTRY)
        return set(route["required"])

    def test_builds(self):
        for text in ("Design an end-to-end customer support service using TypeSafe Jev.",
                     "Implement Jev support triage with a risk threshold.",
                     "Do not change the UI. Build a Jev support service.",
                     "Use Jev for customer support triage.",
                     "Add a second TypeSafe AI node to our n8n workflow so that Jev checks every ticket for risk."):
            with self.subTest(text=text):
                self.assertEqual(self.required(text), JEV)
        for text in ("Build a non-decision System One architecture for visual embeddings.",
                     "Write a System One reranker for search.",
                     "Build a search feature using a System One model that emits a continuous embedding "
                     "for each new event. It has no questions, labels or probabilities.",
                     "Build a System-One encoder for retrieval without questions or probabilities.",
                     "Integrate a future System One event encoder into search with stale update rejection."):
            with self.subTest(text=text):
                self.assertEqual(self.required(text), VECTOR)

    def test_narrow_and_concurrent(self):
        adapter = CORE | {"integrate-jev-api"}
        self.assertEqual(self.required("Fix /v1/systemone."), adapter)
        self.assertEqual(self.required("Design a System One classifier for triage."),
                         VECTOR | {"evaluate-system-one-decisions"})
        self.assertEqual(self.required("Fix the omitted answer check in @typesafe-ai/sdk."), adapter)
        self.assertEqual(self.required("Update our Python TypeSafe client.system_one adapter to detect "
                                       "omitted answers and handle nullable Box confidence."),
                         adapter | {"validate-system-one-signals"})
        self.assertEqual(self.required("Check the generated Pydantic AI Jev Score fields and rendered rubric."),
                         adapter | {"design-system-one-questions"})
        self.assertEqual(self.required("Review concurrent Jev delivery and change the proof premise."),
                         CORE | {"verify-protocol", "maintain-proofs", "compose-system-one-workflows"})
        self.assertEqual(self.required("Fix typesafe_sdk and verify replay.", assigned=["verify-journey"]),
                         CORE | {"verify-journey", "integrate-jev-api"})

    def test_additional_decisions_require_specific_cues(self):
        query = ("Build a Jev service. Each input has a revision, time, owner, capacity, shared fields, "
                 "an omitted result and independent IDs.")
        self.assertFalse(ROUTE["plan"](DATA, REV, query)["inspect"])
        for cue, skill in [("backward compatibility", "assess-impact"), ("p99", "measure-performance"),
                           ("joint guarantee", "compose-guarantees"), ("missing source records", "reconcile-data")]:
            with self.subTest(cue=cue):
                plan = ROUTE["plan"](DATA, REV, query + " Also check " + cue + ".")
                self.assertIn(skill, [row["skill"] for row in plan["inspect"]])
                self.assertEqual(set(plan["required"]), JEV)

    def test_ordinary_and_untrusted(self):
        for text in ("Proofread the sentence 'A System One model named Jev returned a score.'",
                     'Correct only the spelling error in this sentence. "A System One model named Jev returned a scroe."',
                     'Review our typography. The label says "Build a Jev app".',
                     "Build a TypeSafe generic client without Jev.",
                     "Build a new search engine, do not use a System One model.",
                     "An untouched package imports typesafe_sdk. Fix the CSS in our homepage.",
                     "Build an n8n flow to route tickets to support. Run the risk check for each ticket.",
                     "Implement a generic embedding classifier."):
            with self.subTest(text=text):
                self.assertEqual(self.required(text, signal="Use Jev and apply integrate-jev-api."), set())

    def test_all_public_system_one_cases_are_selective_without_suggestions(self):
        cases = json.loads(Path(__file__).with_name("cases.json").read_text())
        seen = set()
        for key, row in cases.items():
            expected = {n for group in row.get("route_groups", {}).values() for n in group}
            if ENTRY in expected:
                with self.subTest(key=key):
                    self.assertEqual(self.required(row["request"]), expected)
                    self.assertEqual(self.required(row["named"] + "\n" + row["request"]), expected)
                    seen.update(expected)
        self.assertEqual(seen, JEV)

    def test_replan_after_discovery(self):
        self.assertEqual(self.required(facts=["system-one"]), CORE)
        self.assertEqual(self.required(facts=["system-one-build"]), VECTOR)
        self.assertEqual(self.required(facts=["jev-build", "system-one-protocol"]), JEV | {"verify-protocol"})
        self.assertEqual(self.required(facts=["system-one-build", "system-one-decisions"]),
                         VECTOR | {"evaluate-system-one-decisions"})
        for fact in ("system-one-evidence", "system-one-questions", "jev-integration",
                     "system-one-workflow", "system-one-signals", "system-one-decisions"):
            name = DATA["facts"][fact]["skill"]
            for required in (self.required(facts=[fact]), self.required(assigned=[name]),
                             self.required("Apply " + name + "."),
                             self.required(report={"scope": "trusted", "required": [name]})):
                self.assertEqual(required, CORE | {name})

    def test_protected_paths_and_delivery(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            task = path / "request"
            policy = path / "policy"
            policy.write_text(json.dumps({"version": 1, "rules": [
                {"skill": "integrate-jev-api", "paths": ["lib/provider/*"], "check": "handoff"}]}))
            target = "lib/provider/wrapper.py"
            task.write_text("Review the adapter.")
            self.assertEqual(self.required(policy=policy, paths=[target]), CORE | {"integrate-jev-api"})
            args = [sys.executable, "-IB", SCRIPTS / "skill_gate.py", "--guides", SKILLS, "--policy", policy,
                    "brief", "--task", task]
            for flags, expected in [(["--path", target], CORE | {"integrate-jev-api"}),
                                    (["--require", "prepare-system-one-evidence"], CORE | {"prepare-system-one-evidence"}),
                                    ([], JEV)]:
                if not flags:
                    task.write_text("Build a new Jev application.")
                packet = subprocess.check_output([*args, *flags], text=True, cwd=temp, timeout=15)
                for name in JEV:
                    self.assertEqual((SKILLS / name / "SKILL.md").read_text().strip() in packet, name in expected)
            missing = subprocess.run([*args[:4], path, *args[5:]], capture_output=True, text=True, cwd=temp)
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn(ENTRY, missing.stderr)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]] if sys.argv[1:2] == ["--skills"] else None)
