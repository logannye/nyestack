"""Private Summit review contract. All examples run with a fresh synthetic home."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills" / "summit-training-data-test-questions"
CLI = SKILL / "scripts" / "history.py"
REVIEW = dict(item="example", version=1, rules="guide-a", mechanism="sampling",
              decision="revise", lesson="Identify the eligible sample.")
RESULT = dict(item="example", version=1, status="returned", finding="too easy",
              lesson="Change the selection criterion.", portal_id="synthetic")
CHECKS = dict.fromkeys(("history", "givens", "inference", "science", "verification",
                        "alternative", "classification", "wording", "grading", "delivery"),
                       "Synthetic reviewer observation.")


def ready(*attempts):
    return dict(REVIEW, decision="advance", prediction="Pools averaged equally",
                modality="text", source="original", checks=CHECKS,
                screen=dict(revision="a" * 64, attempts=attempts, notes="Synthetic observations."))


class HistoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.store = self.home / ".nyestack-summit" / "history.jsonl"

    def command(self, op, *args, data=None, error=None):
        proc = subprocess.run([sys.executable, "-IB", CLI, op, *args], cwd=self.home,
                              env=dict(os.environ, HOME=str(self.home)), timeout=8,
                              input=json.dumps(data), text=True, capture_output=True)
        self.assertEqual(proc.returncode, int(error is not None), proc.stderr)
        if error:
            self.assertIn(error, proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
            return
        if op in ("record", "outcome"):
            self.assertEqual(proc.stdout.strip(), "Recorded private event.")
            return
        result = json.loads(proc.stdout)
        self.assertEqual(result["summit_private_v1"], op)
        return result["data"]

    def test_read_only_until_first_record_and_no_implicit_verdict(self):
        self.assertEqual(self.command("lessons"), [])
        self.assertFalse(self.store.parent.exists())
        self.command("record", data=REVIEW)
        self.assertEqual(self.store.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.store.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(json.loads(self.store.read_text())["data"], REVIEW)
        self.assertEqual(self.command("summary"), [])
        self.assertEqual(self.command("lessons")[0]["lesson"], REVIEW["lesson"])

    def test_versions_rules_and_outcome_updates(self):
        self.command("outcome", data=RESULT, error="record this version")
        self.command("record", data=REVIEW)
        self.command("outcome", data=dict(RESULT, status="pending", finding="received"))
        self.assertEqual(self.command("summary")[0]["decided"], 0)
        self.command("outcome", data=dict(RESULT, reviewer="private observation"))
        self.command("record", data=REVIEW, error="frozen")
        self.command("record", data=dict(REVIEW, version=2))
        self.command("outcome", data=dict(RESULT, version=2, status="accepted", finding="approved"))
        self.command("record", data=dict(REVIEW, item="new", rules="guide-b", related="example"))
        self.command("outcome", data=dict(RESULT, item="new"), error="portal_id")
        self.command("outcome", data=dict(RESULT, item="new", status="duplicate", portal_id="second"))
        self.assertEqual(self.command("summary"), [
            {"rules": "guide-a", "group": "first", "decided": 1, "counts": {"returned": 1}},
            {"rules": "guide-a", "group": "revision", "decided": 1, "counts": {"accepted": 1}},
            {"rules": "guide-b", "group": "first", "decided": 1, "counts": {"duplicate": 1}},
        ])
        self.assertEqual(len(self.command("show", "example")), 5)
        lessons = self.command("lessons")
        self.assertEqual(lessons[0]["lesson"], RESULT["lesson"])
        self.assertNotIn("private observation", json.dumps(lessons))
        self.command("outcome", data=dict(RESULT, version=2), error="terminal outcome")

    def test_same_tally_different_diagnoses(self):
        for code in ("missing_fact", "ambiguity", "contradiction", "cutoff", "unverified", "other"):
            self.command("record", data=ready("sound", code, "reasoning"), error="screen.attempts")
        for match in ("guess", "shortcut", "reasoning"):
            self.command("record", data=ready(match, "reasoning", "reasoning"), error="screen.attempts")
        good = ready("sound", "reasoning", "reasoning")
        self.command("record", data=dict(good, checks={}), error="verification")
        self.command("record", data=good)
        self.assertEqual(len(self.store.read_text().splitlines()), 1)

    def test_unscreened_is_explicit_and_cannot_override_a_failed_run(self):
        data = ready("sound", "missing_fact")
        self.command("record", data=dict(data, screen_limit="restricted"), error="observed attempts")
        del data["screen"]
        self.command("record", data=dict(data, revision="a" * 64), error="unavailable")
        self.command("record", data=dict(data, revision="c" * 64, screen_limit="Restricted to contributor review."))

    def test_cannot_erase_a_failed_screen_for_the_same_material(self):
        prior = ready("sound", "ambiguity", "reasoning")
        self.command("record", data=dict(prior, decision="revise"))
        data = ready("sound", "reasoning", "reasoning")
        self.command("record", data=data, error="frozen screen")
        del data["screen"]
        data.update(screen_limit="unavailable", revision="a" * 64)
        self.command("record", data=data, error="frozen screen")
        self.command("record", data=dict(data, revision="b" * 64))
        self.assertEqual(self.command("lessons")[0]["screened"], False)

    def test_return_is_preserved_and_duplicate_closes_the_item(self):
        self.command("record", data=REVIEW)
        self.command("outcome", data=RESULT)
        for status in ("pending", "accepted"):
            self.command("outcome", data=dict(RESULT, status=status), error="terminal outcome")
        self.command("outcome", data=dict(RESULT, reviewer="Later details"))
        self.command("record", data=dict(REVIEW, version=2))
        self.command("outcome", data=dict(RESULT, status="duplicate", version=2))
        self.command("record", data=dict(REVIEW, version=3), error="closed item")
        self.assertEqual(self.command("summary")[0]["counts"], {"returned": 1})

    def test_all_readbacks_are_recognizable_in_exports(self):
        self.command("record", data=REVIEW)
        self.command("outcome", data=RESULT)
        for args in (["lessons"], ["summary"], ["show", "example"]):
            payload = subprocess.check_output([sys.executable, "-IB", CLI, *args],
                                              env=dict(os.environ, HOME=str(self.home)), timeout=8)
            fixture = self.home / "task.json"
            fixture.write_text(json.dumps({"task": {}, "metadata": json.loads(payload)}))
            run = subprocess.run([sys.executable, "-IB", CLI.with_name("preflight.py"), fixture],
                                 text=True, capture_output=True, timeout=8)
            self.assertEqual(run.returncode, 1)
            self.assertIn("SUM004", run.stderr)

    def test_image_ablation(self):
        data = dict(ready("sound", "reasoning"), modality="image")
        self.command("record", data=data, error="without_image")
        data["screen"]["without_image"] = ["missing_fact", "missing_fact", "guess"]
        self.command("record", data=data, error="without_image")
        data["screen"]["without_image"][-1] = "missing_fact"
        self.command("record", data=data)

    def test_refuse_unsafe_paths_and_damaged_records(self):
        elsewhere = self.home / "other"
        elsewhere.mkdir(mode=0o700)
        self.store.parent.symlink_to(elsewhere)
        self.command("record", data=REVIEW, error="Private history")
        self.assertEqual(list(elsewhere.iterdir()), [])
        self.store.parent.unlink()
        self.store.parent.mkdir(mode=0o700)
        self.store.symlink_to(elsewhere / "note")
        self.command("record", data=REVIEW, error="Private history")
        self.assertFalse((elsewhere / "note").exists())
        self.store.unlink()
        self.store.write_text("broken")
        self.store.chmod(0o644)
        self.command("record", data=REVIEW, error="0600")
        self.store.chmod(0o600)
        self.command("record", data=REVIEW, error="line 1")
        self.assertEqual(self.store.read_text(), "broken")

    def test_private_fields_cannot_change_public_preflight(self):
        def run():
            return subprocess.run([sys.executable, "-IB", CLI.with_name("preflight.py"), "task.json"],
                                  text=True, capture_output=True, timeout=8, cwd=self.home,
                                  env=dict(os.environ, HOME=str(self.home))).stderr
        fixture = self.home / "task.json"
        fixture.write_text('{"task": {}}')
        self.command("record", data=REVIEW)
        before = run()
        self.command("record", data=dict(REVIEW, lesson="Private sentinel"))
        self.assertIn("Private sentinel", str(self.command("lessons")))
        self.assertEqual(before, run())
        fixture.write_text("{}")
        self.assertNotEqual(before, run())

    def test_reject_unexpected_content(self):
        self.command("record", data=dict(REVIEW, solution="example"), error="unexpected field")
        self.command("record", data=dict(REVIEW, version=True), error="positive integer")
        self.assertFalse(self.store.exists())


if __name__ == "__main__":
    unittest.main()
