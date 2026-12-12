"""Check the public fixed-attempt replay against observable outcomes."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/evaluate-reasoning-agents"


class AgentReplayTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name) / "study"
        shutil.copytree(SKILL / "examples", self.work)
        self.plan = self.work / "plan.json"
        self.log = self.work / "runs.json"

    def invoke(self, *args, reject=False):
        result = subprocess.run([sys.executable, "-IB", SKILL / "scripts/replay.py", *args],
                                cwd=self.work, capture_output=True, text=True, timeout=10)
        if reject:
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertEqual(result.stdout, "")
            self.assertIn("rerun", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def example(self, **kwargs):
        return self.invoke("plan.json", "runs.json", **kwargs)

    def test_credit_can_double_while_delivery_stays_flat(self):
        result = self.example()
        self.assertEqual((result["tasks_per_cell"], result["attempts_per_cell"]), (4, 8))
        self.assertEqual(result["record_sha256"], sha256(self.log.read_bytes()).hexdigest())
        self.assertEqual(result["counts"]["old"]["plain"]["judge_accepts"], 2)
        self.assertEqual(result["counts"]["old"]["plain"]["delivered"], 2)
        self.assertEqual(result["counts"]["new"]["search"], {
            "first": 2, "any": 4, "all": 1, "correct_attempts": 5, "failed_attempts": 1,
            "delivered": 2, "missed_available": 2, "abstentions": 0, "judge_accepts": 4,
            "false_accepts": 2, "false_rejects": 0,
        })
        self.assertEqual(result["model_changes"]["plain"], {"wins": ["t3"], "losses": ["t1"], "net_tasks": 0})
        self.assertEqual(result["model_changes"]["search"]["losses"], ["t1"])
        self.assertEqual(result["scaffold_changes"]["old"]["wins"], ["t3"])
        self.assertEqual(result["interaction_net_tasks"], -1)

    def test_documented_cell_counts_match_replay(self):
        result = self.example()
        columns = ("first", "any", "all", "delivered", "judge_accepts")
        expected = {(model, scaffold): [counts[k] for k in columns]
                    for model, cells in result["counts"].items() for scaffold, counts in cells.items()}
        published = {}
        for line in (SKILL / "references/replay.md").read_text().splitlines():
            if line.startswith("| ") and line.split("|")[1].strip() in result["models"]:
                model, scaffold, *numbers = (cell.strip() for cell in line.strip("|").split("|"))
                self.assertNotIn((model, scaffold), published)
                published[model, scaffold] = list(map(int, numbers))
        self.assertEqual(published, expected, "Reconcile the published counts with the raw attempts and rerun replay.py.")

    def test_plan_identity_and_direction(self):
        plan = json.loads(self.plan.read_bytes())
        plan["models"].reverse()
        self.plan.write_text(json.dumps(plan))
        self.assertIn("different plan", self.example(reject=True))
        # An independent fixture with the comparison reversed and the same observations.
        log = json.loads(self.log.read_bytes())
        log["plan_sha256"] = sha256(self.plan.read_bytes()).hexdigest()
        self.log.unlink()
        self.assertEqual(self.invoke("plan.json"), {"plan_sha256": log["plan_sha256"]})
        self.log.write_text(json.dumps(log, sort_keys=True))
        self.assertEqual(self.example()["interaction_net_tasks"], 1)

    def test_every_three_attempt_shape_including_abstention(self):
        # Enumerate all legal choices over hit, miss and recorded failure. The
        # judge deliberately inverts credit on each returned answer.
        rows = {}
        for sequence in product(["C", "c", None], repeat=3):
            for choice in [None] + [i + 1 for i, answer in enumerate(sequence) if answer]:
                rows[str(len(rows))] = {"outputs": sequence, "selected": choice,
                                       "judge": choice is not None and sequence[choice - 1] == "c"}
        self.assertEqual(len(rows), 81)
        plan = json.loads(self.plan.read_bytes())
        plan.update(k=3, answers=dict.fromkeys(rows, "C"))
        self.plan.write_text(json.dumps(plan))
        runs = {m: {s: rows for s in plan["scaffolds"]} for m in plan["models"]}
        self.log.write_text(json.dumps({"plan_sha256": sha256(self.plan.read_bytes()).hexdigest(), "runs": runs}))
        result = self.example()
        counts = result["counts"]["old"]["search"]
        # For each selected slot, nine settings of the two other outputs give a correct return.
        self.assertEqual(counts["delivered"], 27)
        self.assertEqual(counts["false_rejects"], 27)
        self.assertEqual(counts["false_accepts"], 27)
        self.assertEqual(counts["abstentions"], 27)
        self.assertEqual(counts["all"], 4)
        self.assertEqual(counts["any"], 81 - (8 + 3 * 4))
        self.assertEqual(counts["missed_available"], counts["any"] - 27)
        self.assertEqual(result["interaction_net_tasks"], 0)

    def test_missing_replaced_or_extra_identity_holds_all_cells(self):
        original = self.log.read_bytes()
        for level in (["old"], ["new", "plain"], ["new", "plain", "t4"]):
            log = json.loads(original)
            obj = log["runs"]
            for key in level[:-1]:
                obj = obj[key]
            obj["other"] = obj.pop(level[-1])
            self.log.write_text(json.dumps(log))
            error = self.example(reject=True)
            self.assertIn(level[-1], error)
            self.assertIn("other", error)

    def test_invalid_selections_and_unknown_outcomes(self):
        original = self.log.read_bytes()
        for edit in [{"selected": i} for i in (True, 0, -1, 3, 1.0, None)] + [
            {"judge": 1}, {"judge": None}, {"outputs": [None, "B"]},
            {"outputs": ["A"]}, {"outputs": [False, "B"]}, {"outputs": ["A", "B", "C"]},
        ]:
            with self.subTest(edit=edit):
                log = json.loads(original)
                log["runs"]["old"]["plain"]["t1"].update(edit)
                self.log.write_text(json.dumps(log))
                self.assertIn("old/plain/t1", self.example(reject=True))

    def test_duplicate_key_diagnostic_identifies_the_full_path(self):
        raw = self.log.read_text()
        self.log.write_text(raw.replace('"t1":', '"t1":null,"t1":', 1))
        self.assertIn("['runs']['old']['plain']['t1']", self.example(reject=True))
        self.log.write_text('{"a\\nb": 0, "a\\nb": 1}')
        message = self.example(reject=True)
        self.assertIn("duplicate JSON key", message)
        self.assertEqual(len(message.splitlines()), 1)

    def test_ambiguous_or_empty_plan_never_scores(self):
        original = self.plan.read_bytes()
        for change in [{"version": True}, {"models": ["a", "a"]}, {"scaffolds": ["one"]},
                       {"k": 0}, {"k": True}, {"answers": {}}, {"answers": {"t1": None}}]:
            with self.subTest(change=change):
                self.plan.write_text(json.dumps(json.loads(original) | change))
                self.invoke("plan.json", reject=True)
