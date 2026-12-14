"""Check the published facts independently of the generated rubric."""

import json
from pathlib import Path
import re
from runpy import run_path
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
CASE = run_path(str(SKILLS / "qualify-agent-workflows/scripts/swarm_case.py"))


class SwarmCase(unittest.TestCase):
    def test_observable_inventory_and_combined_decision(self):
        decisions = set()
        for seed in range(32):
            case = CASE["generate"](seed)
            self.assertEqual(case, CASE["generate"](seed))
            first, replacement, lead = case["steps"]
            self.assertNotEqual(first["answer"]["complete"], replacement["answer"]["complete"])
            for step in (first, replacement):
                prompt = step["prompt"]
                manifest, received = map(json.loads, re.findall(r"\[[0-9, ]+\]", prompt))
                self.assertEqual(len(manifest), len(received))
                self.assertEqual(step["check"]["missing"], sorted(set(manifest) - set(received)))
                self.assertEqual(step["check"]["duplicates"], sorted(k for k in manifest if received.count(k) > 1))
                self.assertEqual(step["answer"]["complete"], sorted(manifest) == sorted(received))
                self.assertIn(f"tree {step['answer']['tree']}.", prompt)
            target = replacement["answer"]["tree"]
            self.assertIn(f"tree {target}.", lead["prompt"])
            rows = json.JSONDecoder().raw_decode(lead["prompt"].split("Rows in order are ")[1])[0]
            selected = lead["check"]["eligible"]
            self.assertCountEqual([rows[i] for i in selected],
                                  [[2, target, "pages", replacement["answer"]["complete"]],
                                   [2, target, "schema", True]])
            self.assertEqual(lead["answer"], {"tree": target, "accept": replacement["answer"]["complete"]})
            decisions.add(lead["answer"]["accept"])
        self.assertEqual(decisions, {False, True})

    def test_controller_rejects_late_completion_and_accepts_current(self):
        with tempfile.TemporaryDirectory() as directory:
            case = CASE["generate"](7)
            result = CASE["exercise"](Path(directory), SKILLS, case)
            self.assertTrue(result["stale_rejected"])
            self.assertEqual(result["accepted_generation"], 2)
            case["steps"][1]["generation"] = 1
            with self.assertRaisesRegex(ValueError, "two generations"):
                CASE["exercise"](Path(directory), SKILLS, case)


if __name__ == "__main__":
    unittest.main()
