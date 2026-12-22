"""Public CLI contract, using only fabricated formatting fixtures."""
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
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
            "answerPrecision": {"kind": "none"}, "solution": "Step 1. Compare the two fixture values. Step 2. Report their ratio.",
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
    def invoke(self, content, *, members=None, comment=b"", task_comment=b""):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ("task.json" if members is None else "item.zip")
            if members is None:
                path.write_text(content, encoding="utf-8")
            else:
                with zipfile.ZipFile(path, "w") as archive:
                    archive.comment = comment
                    entry = zipfile.ZipInfo("task.json")
                    entry.comment = task_comment
                    archive.writestr(entry, content)
                    for name, data in members.items():
                        archive.writestr(name, data)
            original = path.read_bytes()
            result = subprocess.run(
                [sys.executable, str(CLI), "--profile", "summit", str(path)], cwd=tmp,
                text=True, capture_output=True, check=False, timeout=15,
            )
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(list(Path(tmp).iterdir()), [path])
        return result

    def test_private_history_cannot_ride_along_in_a_package(self):
        record = {"summit_private_v1": "outcome", "data": {"lesson": "private sentinel"}}
        pkg = package()
        pkg["review"] = record
        for members in (None, {}):
            result = self.invoke(json.dumps(pkg), members=members)
            self.assertEqual(result.returncode, 1)
            self.assertIn("review: SUM004", result.stderr)
            self.assertNotIn("private sentinel", result.stderr)
        pkg = package()
        pkg["task"]["referenceFile"] = {"entry": "reference.txt", "fileName": "source.txt"}
        result = self.invoke(json.dumps(pkg), members={"reference.txt": json.dumps(record)})
        self.assertIn("reference.txt: SUM004", result.stderr)

    def test_knowledge_label_is_distinct_from_scientific_text(self):
        pkg = package()
        pkg["task"].update(questionType="Knowledge", questionText="How was knowledge measured in this group?")
        result = self.invoke(json.dumps(pkg), members={})
        self.assertEqual(result.returncode, 1)
        self.assertIn("task.questionType: SUM005", result.stderr)
        pkg["task"]["questionType"] = "Reasoning"
        result = self.invoke(json.dumps(pkg), members={})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("live form", result.stdout)

    def test_narration_is_located_in_the_stem(self):
        pkg = package()
        pkg["task"]["questionText"] = (
            "We induce a response. We can record the signal.\n"
            "We introduce a delay. What is the latency?"
        )
        for members in (None, {}):
            result = self.invoke(json.dumps(pkg), members=members)
            self.assertEqual(result.returncode, 1)
            for pos in (1, 23, 49):
                self.assertIn(f"task.questionText, character {pos}: SUM003", result.stderr)
            self.assertIn("impersonal", result.stderr)
            self.assertIn("preflight.py", result.stderr)

    def test_narration_skips_math_code_quotes_and_other_fields(self):
        pkg = package()
        pkg["task"].update(
            questionText='A type I response is recorded. The label reads “we”. '
                         r'What is $I$ if $\mathrm{We}=1$? ' + "\x60we\x60",
            solution="Step 1. We compare the signals recorded from the two channels.",
            references="Our findings in the sample.",
        )
        result = self.invoke(json.dumps(pkg))
        self.assertEqual(result.returncode, 0, result.stderr)
        for clause in ("I measured the signal.", "Our sample is positive.", "Afterward, we repeat it."):
            with self.subTest(clause=clause):
                pkg["task"]["questionText"] = clause
                self.assertIn("SUM003", self.invoke(json.dumps(pkg)).stderr)

    def test_simulation_wording_is_located_throughout_the_stem(self):
        pkg = package()
        stem = ("In a simulated study, $x=1$.\n"
                "The rate is fixed for the SIMULATION. What is the ratio?")
        pkg["task"]["questionText"] = stem
        for members in (None, {}):
            result = self.invoke(json.dumps(pkg), members=members)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stderr.count("SUM006"), 2)
            for word in ("simulated", "SIMULATION"):
                pos = stem.index(word) + 1
                self.assertIn(f"task.questionText, character {pos}: SUM006", result.stderr)
                self.assertIn(word, result.stderr)
            self.assertIn("hypothetical vignette", result.stderr)
            self.assertIn("preflight.py", result.stderr)

    def test_vignette_allows_stimulation_and_preserves_literal_material(self):
        pkg = package()
        pkg["task"].update(
            questionText=("A nerve is stimulated twice. The label reads “Simulation”. "
                          r"Given $t_{\mathrm{simulated}}$, what is the value of `simulate`?"),
            references="A. Example. Simulated pulse trains.",
            solution="Step 1. Compare the two simulations under identical conditions.",
        )
        result = self.invoke(json.dumps(pkg), members={})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_private_notes_stay_out_of_fields(self):
        pkg = package()
        task = pkg["task"]
        task["references"] = "AI-authored working draft. The recordings are simulated."
        task["rubric"]["criteria"][1]["description"] = "Internal review only"
        task["acceptableAnswerVariants"].append("AI‑authored internal practice")
        for members in (None, {}):
            result = self.invoke(json.dumps(pkg), members=members)
            self.assertEqual(result.returncode, 1)
            for field in ("task.references", "task.rubric.criteria[1].description",
                          "task.acceptableAnswerVariants[1]"):
                self.assertIn(field, result.stderr)
            self.assertIn("private handoff", result.stderr)
            self.assertIn("preflight.py", result.stderr)

    def test_drafting_notes_are_reported_without_rewriting_the_export(self):
        for note in ("AI assistance", "AI‑assisted writing", "AI writing", "AI-assisted.",
                     "LLM-generated text", "AI-generated", "Assisted by AI",
                     "Written with the help of AI", "Drafted by ChatGPT",
                     "Edited using a language model", "AI-generated solution"):
            with self.subTest(note=note):
                pkg = package()
                position = len(pkg["task"]["solution"]) + 2
                pkg["task"]["solution"] += " " + note
                result = self.invoke(json.dumps(pkg))
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"task.solution, character {position}: SUM001", result.stderr)
                self.assertIn("required declarations", result.stderr)
        pkg = package()
        pkg["task"]["referenceFile"] = {"entry": "reference.txt", "fileName": "source.txt"}
        result = self.invoke(json.dumps(pkg), members={"reference.txt": "Edited with AI"})
        self.assertIn("reference.txt, character 1: SUM001", result.stderr)

    def test_ai_as_a_scientific_subject_is_not_a_drafting_note(self):
        pkg = package()
        pkg["task"]["references"] = "A. Example. AI-assisted imaging in clinical practice."
        pkg["task"]["questionText"] = "Which sample was measured by the AI system?"
        result = self.invoke(json.dumps(pkg), members={})
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_zip_checks_final_inventory_and_comments(self):
        content = json.dumps(package())
        result = self.invoke(content, members={})
        self.assertEqual(result.returncode, 0, result.stderr)
        for members, comment, task_comment, problem in (
            ({"review.md": "pilot results"}, b"", b"", "review.md"),
            ({"reference.txt": "draft"}, b"", b"", "reference.txt"),
            ({}, b"private note", b"", "ZIP comment"),
            ({}, b"", b"private note", "task.json comment"),
        ):
            with self.subTest(problem=problem):
                result = self.invoke(content, members=members, comment=comment, task_comment=task_comment)
                self.assertEqual(result.returncode, 1)
                self.assertIn(problem, result.stderr)

    def test_zip_with_assets_and_scientific_terminology(self):
        pkg = package()
        pkg["task"].update(
            modality="image_reference", taskType="image_classification_identification",
            image={"entry": "image.png"}, imageCreationTool="Inkscape",
            imageNecessityExplanation="The shaded segment identifies the site.",
            references="A. Example. AI in diagnostic imaging.",
            referenceFile={"entry": "reference.txt", "fileName": "notes.txt"},
        )
        content = json.dumps(pkg)
        members = {"reference.txt": "The recordings are simulated.", "image.png": b"fixture"}
        result = self.invoke(content, members=members)
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in members:
            result = self.invoke(content, members={k: v for k, v in members.items() if k != name})
            self.assertEqual(result.returncode, 1)
            self.assertIn(name, result.stderr)
        members["reference.txt"] = "AI-authored working draft"
        result = self.invoke(content, members=members)
        self.assertEqual(result.returncode, 1)
        self.assertIn("reference.txt", result.stderr)

    def test_duplicate_task_cannot_mask_another_copy(self):
        with self.assertWarnsRegex(UserWarning, "Duplicate name"):
            result = self.invoke(json.dumps(package()), members={"task.json": "{}"})
        self.assertEqual(result.returncode, 1)
        self.assertIn("duplicate entries", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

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

    def test_form_minimum_lengths(self):
        for field, minimum in (("questionText", 30), ("solution", 50)):
            for members in (None, {}):
                with self.subTest(field=field, archive=members is not None):
                    pkg = package()
                    pkg["task"][field] = "x" * (minimum - 1)
                    result = self.invoke(json.dumps(pkg), members=members)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(f"task.{field}: SUM007", result.stderr)
                    self.assertIn(f"at least {minimum}", result.stderr)
                    self.assertIn("preflight.py", result.stderr)
                    pkg["task"][field] += "x"
                    result = self.invoke(json.dumps(pkg), members=members)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    for selection in ("Reasoning", "Original", "Published source"):
                        self.assertIn(selection, result.stdout)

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


class IndependentTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "task.json"
        self.dest = self.root / "item.zip"
        self.pkg = package()
        self.task = self.pkg["task"]
        self.task["references"] = "Derived from the stated observations."

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-IB", CLI, *args], cwd=self.root,
                              text=True, capture_output=True, check=False, timeout=15)

    def build(self, *, error=None):
        data = json.dumps(self.pkg).encode()
        self.source.write_bytes(data)
        result = self.run_cli(self.source, "--build", self.dest)
        self.assertEqual(self.source.read_bytes(), data)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(self.dest.exists())
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Created and checked", result.stdout)
            with zipfile.ZipFile(self.dest) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(archive.read("task.json"), data)
                self.assertFalse(archive.comment)

    def test_default_review_and_profile_separation(self):
        self.task["questionText"] = "We tested the simulated pulse train. What is the ratio?"
        self.task["references"] += " Source title, AI-generated text."
        self.build()
        for path in (self.dest, self.source):
            check = self.run_cli(path)
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertIn("Independent v1", check.stdout)
            self.assertNotRegex(check.stdout, "portal|contributor|live form|Summit")
            strict = self.run_cli("--profile", "summit", path)
            self.assertNotEqual(strict.returncode, 0)
            self.assertIn("SUM001", strict.stderr)
        other = self.root / "portal.zip"
        denied = self.run_cli("--profile", "summit", self.source, "--build", other)
        self.assertIn("read-only", denied.stderr)
        self.assertFalse(other.exists())

    def test_build_reads_only_declared_siblings_and_never_replaces(self):
        note = self.root / "private.txt"
        note.write_text("private note A")
        self.build()
        with zipfile.ZipFile(self.dest) as archive:
            self.assertEqual(archive.namelist(), ["task.json"])
        v1 = self.dest.read_bytes()
        note.write_text("private note B")
        self.dest = self.root / "v2.zip"
        self.build()
        self.assertEqual(self.dest.read_bytes(), v1)
        self.task["references"] = "New public reference."
        self.source.write_text(json.dumps(self.pkg))
        error = self.run_cli(self.source, "--build", self.dest)
        self.assertIn("already exists", error.stderr)
        self.assertEqual(self.dest.read_bytes(), v1)
        self.dest = self.root / "v3.zip"
        self.build()
        self.assertNotEqual(self.dest.read_bytes(), v1)

    def test_export_refuses_private_or_unreviewed_fields(self):
        for obj in (self.pkg, self.task, self.task["rubric"], self.task["rubric"]["criteria"][0],
                    self.task["answerPrecision"]):
            obj["review"] = {"notes": "confidential"}
            self.build(error="LAB001")
            del obj["review"]
        self.task["imageCreationTool"] = "unrelated metadata"
        self.build(error="LAB001 task.imageCreationTool")
        del self.task["imageCreationTool"]
        self.task["answerPrecision"]["digits"] = {"notes": "internal"}
        self.build(error="LAB001 task.answerPrecision.digits")
        del self.task["answerPrecision"]["digits"]
        self.task["references"] = "internal review only"
        self.build(error="SUM001")
        self.task["references"] = ""
        self.build(error="LAB003")
        self.task["references"] = "public reference"
        self.task["rubric"]["criteria"][0]["points"] = 1
        self.build(error="exactly ten")

    def test_multichoice_has_one_key_source(self):
        self.task.update(answerType="multiple_choice",
                         multipleChoiceOptions=["1/2", "red", "blue", "green", "white"])
        self.build(error="LAB002")
        self.task.update(finalAnswer=[], acceptableAnswerVariants=[])
        self.build()

    def test_declared_assets_validate_before_writing(self):
        self.task["referenceFile"] = {"entry": "../private.txt"}
        self.build(error="referenceFile.entry")
        self.task["referenceFile"] = {"entry": "reference.txt", "fileName": "/private/source.txt"}
        self.build(error="LAB001 task.referenceFile.fileName")
        self.task["referenceFile"] = {"entry": "reference.txt"}
        ref = self.root / "reference.txt"
        self.build(error="LAB004")
        ref.symlink_to(self.source)
        self.build(error="LAB004")
        ref.unlink()
        ref.write_text("internal review only")
        self.build(error="SUM001")
        ref.write_text("Public citation")
        self.task.update(modality="image_reference", taskType="image_classification_identification",
                         image={"entry": "image.png"}, imageCreationTool="drawing",
                         imageNecessityExplanation="The exhibit provides the observation.")
        image = self.root / "image.png"
        image.touch()
        self.build(error="LAB004")
        image.write_bytes(b"binary fixture")
        self.build()
        with zipfile.ZipFile(self.dest) as archive:
            self.assertEqual(archive.namelist(), ["task.json", image.name, ref.name])
            for member in (image, ref):
                self.assertEqual(archive.read(member.name), member.read_bytes())


if __name__ == "__main__":
    unittest.main()
