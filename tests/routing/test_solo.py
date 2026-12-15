"""Public single-agent regression checks. No model calls or execution of tools during selection."""

import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2] / "skills"
if len(sys.argv) == 3 and sys.argv[1] == "--skills":
    ROOT = Path(sys.argv[2]).resolve()
SCRIPT = ROOT / "engineering-mode/scripts/route.py"
API = run_path(str(SCRIPT))
DATA, REV = API["REG"]["load"]()


class Solo(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)

    def cli(self, *args, script=SCRIPT, code=0):
        proc = subprocess.run([sys.executable, "-IB", script, *args], text=True,
                              cwd=self.home, capture_output=True, timeout=20)
        self.assertEqual(proc.returncode, code, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout if not code else proc.stderr

    def plan(self, text, *args):
        return json.loads(self.cli("plan", "--query", text, "--json", *args))

    def test_purpose_and_ordinary_neighbors(self):
        for question, skill in [
            ("Will the previous client understand the new output?", "assess-impact"),
            ("Can users reach every field with just the keyboard?", "design-user-experience"),
            ("Is this a randomized encouragement design?", "identify-causal-effects"),
            ("Review the regression test for a response that permits ties.", "test-contract"),
            ("Can we ship a result from a cold cache benchmark?", "measure-performance"),
        ]:
            with self.subTest(question=question):
                plan = self.plan(question)
                self.assertEqual(plan["required"], [])
                self.assertIn(skill, [i["skill"] for i in plan["inspect"]][:2])
        for edit in ('Change the title case of "Cache invalidation".',
                     'Fix the capitalization of "New exports for older clients".'):
            self.assertEqual(self.plan(edit)["state"], "ordinary")
            forced = self.plan(edit, "--require", "test-contract", "--limit", "0")
            self.assertEqual(forced["required"], ["test-contract"])
        changed = self.plan(edit + " Then check backward compatibility.")
        self.assertEqual(changed["inspect"][0]["skill"], "assess-impact")
        self.assertEqual(self.plan(edit, "--fact", "compatibility-review")["required"], ["assess-impact"])

    def test_every_active_specialist_can_be_found_from_its_own_registry(self):
        search = API["Search"](DATA)
        for name, row in DATA["decisions"].items():
            if name in DATA["aliases"]:
                continue
            for field in ("cue", "when"):
                with self.subTest(skill=name, field=field):
                    plan = API["plan"](DATA, REV, row[field], search=search)
                    self.assertIn(name, [i["skill"] for i in plan["inspect"]] + plan["required"])
        self.assertEqual(self.plan('Translate the theorem into French.')["state"], "ordinary")
        self.assertEqual(self.plan('Translate the physical model into typed equations.')["state"], "inspect")

    def test_later_question_survives_a_strong_first_match(self):
        prompt = ("Check the stale cache, materialized view, cache invalidation and checkpoint replay. "
                  "Then review keyboard navigation.")
        plan = self.plan(prompt, "--limit", "2")
        self.assertEqual([row["skill"] for row in plan["inspect"]],
                         ["verify-incremental-computation", "design-user-experience"])
        self.assertEqual(plan["required"], [])
        self.assertEqual(self.plan(prompt, "--limit", "1")["inspect"], plan["inspect"][:1])
        result = self.cli("plan", "--fact", "source-coverage", "--fact", "reuse")
        self.assertIn("Wait for  reconcile-data", result)

    def test_catalog_and_open_every_guide(self):
        directory = json.loads(self.cli("catalog", "--json"))
        self.assertEqual(directory["unavailable"], {})
        groups = [g for view in directory["views"].values() for g in view.values()]
        self.assertEqual((len(directory["views"]), len(groups)), (10, 37))
        methods = directory["views"]["Mathematical research and proof methods"]
        self.assertEqual({key: len(items) for key, items in methods.items()}, {
            "Mathematical research": 7, "Finite structures and games": 4, "Number theory": 5,
            "Algebra and geometry": 6, "Analysis and dynamics": 4, "Logic and foundations": 3})
        self.assertCountEqual([name for group in groups for name in group], DATA["decisions"])
        for name in ["engineering-mode", *DATA["decisions"]]:
            with self.subTest(skill=name):
                body = (ROOT / name / "SKILL.md").read_text().rstrip()
                opened = API["open_guide"](DATA, name, ROOT)
                self.assertIn(body, opened)
                if name != "engineering-mode":
                    row = DATA["decisions"][name]
                    self.assertIn(row["evidence"], opened)
                    self.assertIn(row["reopen"], opened)
                    for filename in row["assets"]:
                        self.assertIn(f"{name}/scripts/{filename}", opened)

    def test_tools_are_described_without_executing_them(self):
        partial = self.home / "isolated install"
        for name in ["engineering-mode", "assess-impact"]:
            shutil.copytree(ROOT / name, partial / name)
        tool = partial / "assess-impact/scripts/collect_imports.py"
        tool.write_text('"""Fixture purpose."""\nraise RuntimeError("do not run")\n')
        script = partial / "engineering-mode/scripts/route.py"
        self.assertIn("Fixture purpose.", self.cli("open", "assess-impact", script=script))
        tool.unlink()
        self.assertIn("collect_imports.py", self.cli("open", "assess-impact", script=script, code=2))
        self.assertIn("Restore missing", self.cli("catalog", script=script, code=1))
        self.assertIn("registered", self.cli("open", "../engineering-mode", code=2))

    def test_rehearsal_entry_points(self):
        for skill, script in [("verify-incremental-computation", "try_specialists.py"),
                              ("certify-optimization", "science.py")]:
            row = json.loads(self.cli("show", skill))
            example = row["tool_notes"][0]["example"]
            self.assertEqual(example[:2], ["python3", "-IB"])
            self.assertTrue(Path(example[2]).samefile(SCRIPT.with_name(script)), example[2])
            result = json.loads(self.cli(*example[3:], script=example[2]))
            if skill == "certify-optimization":
                self.assertEqual(result["status"], "verified")
            else:
                self.assertTrue(result[skill]["held"])
                self.assertIn("allowed", result[skill])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]] if sys.argv[1:2] == ["--skills"] else None)
