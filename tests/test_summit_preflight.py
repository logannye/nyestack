"""Public CLI contract, using only fabricated formatting fixtures."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills" / "summit-training-data-test-questions" / "scripts" / "preflight.py"


def package():
    return {
        "schema_version": "summit-task-package-v1",
        "task": {
            "domain": "biology_medicine", "field": "molecular_cell_genomics",
            "subdomain": "Formatting fixture", "modality": "text_only",
            "taskType": "not_applicable", "answerType": "exact_match",
            "questionText": r"Fixture $\mathrm{C}1^{\prime\prime}$, ${}^{18}\mathrm{O}$, $\{x\}$.",
            "finalAnswer": [r"$\frac{1}{2}$"], "acceptableAnswerVariants": ["one half"],
            "answerPrecision": {"kind": "none"}, "solution": "Step 1. Fixture only.",
            "rubric": {
                "criteria": [
                    {"id": "a", "description": "Gives 1/2.", "points": 5, "isFinalAnswer": True},
                    {"id": "b", "description": "Fixture B", "points": 3, "isFinalAnswer": False},
                    {"id": "c", "description": "Fixture C", "points": 2, "isFinalAnswer": False},
                ],
                "commonWrongAnswers": ["11/2"],
            },
        },
    }


class PreflightTest(unittest.TestCase):
    def invoke(self, content):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "task.json"
            path.write_text(content, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(CLI), str(path)], cwd=tmp,
                text=True, capture_output=True, check=False, timeout=15,
            )
            self.assertEqual(path.read_text(encoding="utf-8"), content)
            self.assertEqual(list(Path(tmp).iterdir()), [path])
        return result

    def test_format_passes_and_reports_manual_preview(self):
        pkg = package()
        pkg["task"]["solution"] += "$x\t+\r y$"
        pkg["task"]["solution"] += " Ignore inline code \x60$FOO\x60 and escaped currency " + r"\$4."
        result = self.invoke(json.dumps(pkg))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("portal preview", result.stdout)

    def test_sized_fields_and_delimiters(self):
        for name, value, message in (
            ("questionText", "x" * 3001, "3000"),
            ("solution", "x" * 30001, "30000"),
            ("questionText", "$x", "unclosed"),
            ("questionText", r"$\frac{1}{2$", "braces"),
            ("questionText", r"$\\mathrm{O}$", "double backslash"),
            ("questionText", r"\(\mathrm{O}\)", "delimiters"),
            ("questionText", "$", "unclosed"),
            ("questionText", "$$", "single-dollar"),
            ("questionText", "$x\times y$", "JSON escape"),
            ("questionText", "$x\right)$", "JSON escape"),
            ("questionText", "$\x0crac{1}{2}$", "control character"),
        ):
            with self.subTest(name=name, message=message):
                pkg = package()
                pkg["task"][name] = value
                result = self.invoke(json.dumps(pkg))
                self.assertEqual(result.returncode, 1)
                self.assertIn(message, result.stderr)

    def test_boundary_lengths_and_decimal_points(self):
        pkg = package()
        task = pkg["task"]
        task["questionText"] = "x" * 3000
        task["solution"] = "y" * 30000
        for row, value in zip(task["rubric"]["criteria"], (5.6, 3.3, 1.1)):
            row["points"] = value
        result = self.invoke(json.dumps(pkg))
        self.assertEqual(result.returncode, 0, result.stderr)
        content = json.dumps(pkg).replace('"points": 1.1', '"points": 1.100000000000000000000000001')
        self.assertIn("ten total", self.invoke(content).stderr)
        content = json.dumps(pkg).replace('"points": 1.1', '"points": NaN')
        self.assertIn("not a JSON number", self.invoke(content).stderr)

    def test_missing_fields_and_unsupported_profile(self):
        pkg = package()
        del pkg["task"]["questionText"]
        result = self.invoke(json.dumps(pkg))
        self.assertEqual(result.returncode, 1)
        self.assertIn("questionText", result.stderr)
        pkg["task"].update(domain="other")
        result = self.invoke(json.dumps(pkg))
        self.assertEqual(result.returncode, 1)
        self.assertIn("manual checklist", result.stderr)
        self.assertNotIn("questionText", result.stderr)

    def test_multiple_choice_and_image_profiles(self):
        options = ["1/2", "red", "blue", "green", "white"]
        image = dict(modality="image_reference", taskType="image_classification_identification",
                     image={"entry": "image.png"}, imageCreationTool="Drawing tool",
                     imageNecessityExplanation="The contributor reads a value from the figure.")
        mc = dict(answerType="multiple_choice", multipleChoiceOptions=options)
        for fields in (mc, image, dict(image, **mc)):
            with self.subTest(fields=fields):
                pkg = package()
                pkg["task"].update(fields)
                if "multipleChoiceOptions" in fields:
                    # Only the first option supplies the key in this profile.
                    pkg["task"]["finalAnswer"] = ["unused"]
                result = self.invoke(json.dumps(pkg))
                self.assertEqual(result.returncode, 0, result.stderr)
        for changes, reason in (
            (dict(mc, multipleChoiceOptions=options[:-1]), "five to twelve"),
            (dict(mc, multipleChoiceOptions=options[:-1] + ["red"]), "distinct"),
            (dict(mc, multipleChoiceOptions=["not the rubric key"] + options), "state the key"),
            (dict(image, image={"entry": "../image.png"}), "image.entry"),
            (dict(image, taskType="not_applicable"), "taskType"),
            (dict(image, imageNecessityExplanation=""), "imageNecessityExplanation"),
            (dict(image, imageCreationTool=""), "imageCreationTool"),
            (dict(modality="text_only", image={"entry": "image.png"}), "no image"),
        ):
            with self.subTest(reason=reason):
                pkg = package()
                pkg["task"].update(changes)
                result = self.invoke(json.dumps(pkg))
                self.assertEqual(result.returncode, 1)
                self.assertIn(reason, result.stderr)

    def test_rejects_inconsistent_rubric(self):
        for field, bad, message in (
            ("points", 4, "ten total"), ("isFinalAnswer", False, "exactly one"),
            ("description", "Gives 11/2.", "state the key"),
            ("description", "Gives -1/2.", "state the key"),
            ("id", "b", "unique"),
        ):
            with self.subTest(field=field, bad=bad):
                pkg = package()
                pkg["task"]["rubric"]["criteria"][0][field] = bad
                result = self.invoke(json.dumps(pkg))
                self.assertEqual(result.returncode, 1)
                self.assertIn(message, result.stderr)

    def test_parse_errors_and_conflicts(self):
        pkg = package()
        pkg["task"]["rubric"]["commonWrongAnswers"] = ["1/2"]
        result = self.invoke(json.dumps(pkg))
        self.assertEqual(result.returncode, 1)
        self.assertIn("commonWrongAnswers", result.stderr)
        for bad in ('{"task": {}, "task": {}}', '{"task": '):
            result = self.invoke(bad)
            self.assertEqual(result.returncode, 1)
            self.assertNotIn("Traceback", result.stderr)

    def test_family_and_precision_scope(self):
        for name, bad in (("answerType", "unknown"), ("field", {}),
                          ("answerPrecision", {"kind": "significant_figures", "digits": True}),
                          ("finalAnswer", ["a", "b"])):
            with self.subTest(name=name):
                pkg = package()
                pkg["task"][name] = bad
                result = self.invoke(json.dumps(pkg))
                self.assertEqual(result.returncode, 1)
                self.assertIn(name, result.stderr)
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
