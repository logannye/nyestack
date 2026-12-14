"""Check controller handoffs using the installed session commands and actual dispatch receipts."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[2] / "skills"
API = "design-interface"
CONTRACT = "test-contract"


class SessionJourney(unittest.TestCase):
    """Each command runs in a new process outside the skills directory."""

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.repo = self.root / "worker"
        self.scripts = SKILLS / "engineering-mode/scripts"
        self.db = self.root / "work.db"
        self.policy = self.root / "policy.json"
        self.policy.write_text(json.dumps({"version": 1, "require_delivery": True, "rules": [
            {"skill": API, "paths": ["api.json"], "check": "handoff"}
        ]}))
        self.task = self.root / "review.txt"
        self.task.write_text("Review the field type and its consumer contract.")
        self.repo.mkdir()
        self.git("init", "-q")
        (self.repo / "api.json").write_text('{"count":"integer"}\n')
        self.git("add", "api.json")
        self.git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "-c", f"core.hooksPath={self.root / 'no-hooks'}",
                 "commit", "-qm", "Publish fixture")
        self.tree = self.git("rev-parse", "HEAD^{tree}")
        self.command("start", "--owner", "lead", "--task", self.task, "--policy", self.policy,
                     "--subject", self.tree, "--stage", "work", "--path", "api.json", "--require", CONTRACT)

    def invoke(self, *args, reject=False):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        proc = subprocess.run(args, cwd=self.root, env=env, text=True, capture_output=True, timeout=15)
        if reject:
            self.assertNotEqual(proc.returncode, 0, args)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertTrue(proc.stderr.strip())
            self.assertFalse(proc.stdout)
        else:
            self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout

    def git(self, *args):
        return self.invoke("git", "-C", self.repo, *args).strip()

    def command(self, action, *args, reject=False):
        guard = [] if action in ("start", "status") else ["--expect", self.token]
        raw = self.invoke(sys.executable, "-IB", self.scripts / "session.py", action, "--db", self.db,
                          *guard, *args, reject=reject)
        if reject:
            return
        state = json.loads(raw)
        if action == "status":
            self.assertEqual(state["token"], self.token)
        self.token = state["token"]
        self.assertCountEqual(state["required"], [API, CONTRACT])
        return state

    def assign(self, name, *skills):
        task = self.root / f"{name}.txt"
        task.write_text(f"Inspect the count field for {name}.\n")
        args = [arg for skill in skills for arg in ("--skill", skill)]
        if API in skills:
            args.extend(["--path", "api.json"])
        plan = self.command("assign", "--worker", name, "--task", task, *args)
        log = self.root / f"{name}.receipt"
        packet = self.invoke(sys.executable, "-IB", self.scripts / "skill_gate.py", "--policy", self.policy,
                             "dispatch", *plan["dispatch_args"], "--delivery-log", log, "--result-repo", self.repo,
                             "--", sys.executable, "-IB", "-c", "import sys; sys.stdout.write(sys.stdin.read())")
        self.assertTrue(packet.endswith(task.read_text()))
        receipt = json.loads(log.read_text())
        self.assertEqual(receipt["assignment"], plan["assignment"])
        self.assertEqual(receipt["result_tree"], self.tree)
        self.assertEqual(receipt["task_sha256"], sha256(task.read_bytes()).hexdigest())
        self.assertCountEqual(receipt["guide_sha256"], skills)
        for skill in skills:
            guide = SKILLS / skill / "SKILL.md"
            self.assertEqual(packet.count(guide.read_text()), 1)
            self.assertEqual(receipt["guide_sha256"][skill], sha256(guide.read_bytes()).hexdigest())
        return plan["assignment"]

    def record(self, name, assignment, *, reviewer="observer", reject=False):
        observed = json.loads(self.git("show", "HEAD:api.json"))
        self.assertEqual(observed, {"count": "integer"})
        evidence = self.root / f"{name}.evidence"
        evidence.write_text(json.dumps({"tree": self.tree, "field": observed, "assignment": assignment}))
        return self.command("record", "--assignment", assignment, "--delivery-log", self.root / f"{name}.receipt",
                            "--result-tree", self.tree, "--reviewer", reviewer, "--verdict", "pass",
                            "--evidence", evidence, reject=reject)

    def handoff(self, reject=False):
        return self.command("handoff", "--subject", self.tree, "--stage", "work", reject=reject)

    def test_dispatch_to_review_to_handoff(self):
        assignment = self.assign("author", API, CONTRACT)
        self.assertCountEqual(self.command("status")["pending"], [API, CONTRACT])
        self.handoff(reject=True)
        self.assertIn(assignment, self.command("status")["attempts"])
        self.record("author", assignment, reviewer="AUTHOR", reject=True)
        self.assertEqual(self.record("author", assignment)["pending"], [])
        result = self.handoff()
        brief = self.invoke(sys.executable, "-IB", self.scripts / "skill_gate.py", "--policy", self.policy,
                            "brief", "--task", self.task, *result["gate_args"])
        for name in (API, CONTRACT):
            self.assertIn((SKILLS / name / "SKILL.md").read_text(), brief)

    def test_delivery_does_not_substitute_for_review(self):
        assignment = self.assign("producer", API, CONTRACT)
        receipt = self.root / "producer.receipt"
        evidence = self.root / "copy"
        evidence.write_text(json.dumps(json.loads(receipt.read_text())))
        self.command("record", "--assignment", assignment, "--delivery-log", receipt, "--result-tree", self.tree,
                     "--verdict", "pass", "--reviewer", "outside", "--evidence", evidence, reject=True)
        self.assertEqual(self.record("producer", assignment)["pending"], [])

    def test_wrong_receipt_preserves_pending_decisions(self):
        assignment = self.assign("producer", API, CONTRACT)
        log = self.root / "producer.receipt"
        original = json.loads(log.read_text())
        for key, value in [("assignment", "obsolete"), ("result_tree", "e" * len(self.tree)),
                           ("task_sha256", "a" * 64), ("guide_sha256", {API: original["guide_sha256"][API]}),
                           ("guide_sha256", {**original["guide_sha256"], API: "b" * 64}),
                           ("guide_sha256", {**original["guide_sha256"], "design-retries": "c" * 64})]:
            with self.subTest(field=key, value=value):
                log.write_text(json.dumps({**original, key: value}))
                self.record("producer", assignment, reject=True)
        log.write_text(json.dumps(original, sort_keys=True))
        task = self.root / "producer.txt"
        saved = task.read_text()
        task.write_text("A different question about the same field.")
        self.record("producer", assignment, reject=True)
        task.write_text(saved)
        self.assertCountEqual(self.command("status")["pending"], [API, CONTRACT])
        self.assertEqual(self.record("producer", assignment)["pending"], [])

    def test_reassignment_preserves_other_workers(self):
        first = self.assign("early", API)
        other = self.assign("parallel", CONTRACT)
        self.command("reopen", "--skill", API, "--reason", "The original worker stopped.")
        current = self.assign("replacement", API)
        self.assertNotEqual(first, current)
        self.record("early", first, reject=True)
        self.assertEqual(self.record("parallel", other)["pending"], [API])
        self.handoff(reject=True)
        self.record("replacement", current)
        self.record("early", first, reject=True)
        self.assertEqual(self.handoff()["pending"], [])

    def test_changed_evidence_blocks_handoff_until_rechecked(self):
        assignment = self.assign("original", API, CONTRACT)
        self.record("original", assignment)
        evidence = self.root / "original.evidence"
        saved = evidence.read_bytes()
        evidence.write_text("A different observation.")
        self.handoff(reject=True)
        evidence.write_bytes(saved)
        receipt = self.root / "original.receipt"
        receipt.unlink()
        self.handoff(reject=True)
        reopened = self.command("reopen", "--skill", CONTRACT, "--reason", "Repeat the readback.")
        self.assertCountEqual(reopened["pending"], [API, CONTRACT])
        new = self.assign("repeat", API, CONTRACT)
        self.record("repeat", new)
        self.assertEqual(self.handoff()["pending"], [])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--skills":
        SKILLS = Path(sys.argv[2]).resolve()
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        unittest.main()
