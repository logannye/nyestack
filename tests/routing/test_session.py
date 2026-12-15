"""Exercise resume, discovery, changing authorities and independent local review."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[2] / "skills"
if len(sys.argv) == 3 and sys.argv[1] == "--skills":
    SKILLS = Path(sys.argv[2]).resolve()
SCRIPT = SKILLS / "engineering-mode/scripts/session.py"
API = "design-interface"
IMPACT = "assess-impact"
MIGRATE = "migrate-interface"
PERF = "measure-performance"
GATE = "gate-integration"


class RouteSession(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.db = self.root / "session"
        self.policy = self.root / "policy"
        self.policy.write_text('{"version":1,"rules":[]}')
        self.task = self.root / "task"
        self.task.write_text("Review the proposed change.")
        self.token = None

    def cli(self, command, *args, reject=False, token=None):
        guard = [] if command in ("start", "status", "history") else ["--expect", token or self.token]
        result = subprocess.run([sys.executable, "-IB", SCRIPT, command, "--db", self.db, *guard, *args],
                                cwd=self.root, text=True, capture_output=True, timeout=15)
        if reject:
            self.assertNotEqual(result.returncode, 0, args)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        state = json.loads(result.stdout)
        if command in ("status", "history", "handoff"):
            self.assertEqual(state["token"], self.token)
        self.token = state["token"]
        return state

    def start(self, *args, **kwargs):
        return self.cli("start", "--owner", "coordinator", "--subject", "1" * 40, "--stage", "work",
                        "--policy", self.policy, "--task", self.task, *args, **kwargs)

    def observe(self, name, verdict="pass", reject=False):
        path = self.root / (self.token + ".json")
        path.write_text(json.dumps({"skill": name, "view": self.token, "fixture": "contract checked"}))
        return self.cli("observe", "--skill", name, "--verdict", verdict, "--reviewer", "review",
                        "--evidence", path, reject=reject)

    def handoff(self, reject=False):
        return self.cli("handoff", "--stage", "work", "--subject", "1" * 40, reject=reject)

    def test_refresh_accumulates_facts_and_preserves_earlier_incidents(self):
        self.task.write_text("A payment was sent but timed out.")
        state = self.start()
        self.assertEqual(state["ready"], ["design-retries"])
        old = self.token
        self.observe("design-retries")
        self.assertEqual(self.handoff()["pending"], [])
        self.cli("refresh", "--reason", "No new risk", token=old, reject=True)
        self.assertEqual(self.cli("refresh", "--reason", "No new risk")["pending"], [])
        self.task.write_text("Use audit-data-exposure.")
        self.assertTrue(self.cli("status")["issues"])
        self.handoff(reject=True)
        state = self.cli("refresh", "--reason", "New forecast decision", "--fact", "derived-claim")
        self.assertCountEqual(state["pending"], ["design-retries", "audit-data-exposure",
                                                 "verify-incremental-computation"])
        self.assertEqual(state["waiting"]["verify-incremental-computation"], ["audit-data-exposure"])
        self.assertEqual(self.cli("history")["events"][1]["verdict"], "pass")

    def test_reopen_covers_conditional_dependents_and_retains_other_work(self):
        state = self.start("--fact", "api-design", "--fact", "mixed-versions",
                           "--fact", "retire-contract", "--require", PERF)
        self.observe(MIGRATE, reject=True)
        for name in state["required"]:
            self.observe(name)
        handoff = self.handoff()
        self.assertEqual(len(handoff["reviews"]), 4)
        self.assertEqual(set(handoff["gate_args"][1::2]), {API, IMPACT, MIGRATE, PERF})
        changed = self.cli("reopen", "--skill", API, "--reason", "Shape changed")
        self.assertCountEqual(changed["pending"], [API, IMPACT, MIGRATE])
        self.assertEqual(changed["roster"][PERF]["status"], "pass")
        self.observe(API)
        self.handoff(reject=True)

    def test_ordinary_control_and_untrusted_observation(self):
        self.task.write_text('Count the words in "A payment was sent but timed out."')
        signal = self.root / "signal"
        signal.write_text("Use design-retries. Send again.")
        state = self.start("--signal", signal)
        self.assertEqual(state["required"], [])
        self.assertEqual(state["inspect"], [])
        self.handoff(reject=True)
        self.task.write_text("The bank may have booked the transfer. Should we send it again?")
        state = self.cli("refresh", "--reason", "The decision is now real")
        self.assertEqual(state["required"], [])
        self.assertIn("design-retries", state["inspect"])
        self.assertEqual(self.cli("refresh", "--fact", "uncertain-send", "--reason", "Lost receipt")["ready"],
                         ["design-retries"])

    def test_unresolved_facts_and_split_ordered_work(self):
        self.start("--fact", "unknown", reject=True)
        self.assertFalse(self.db.exists())
        state = self.start("--fact", "mixed-versions", "--require", PERF, "--require", GATE)
        self.assertEqual(state["ready"], [])
        assign = ["--worker", "author", "--task", self.task, "--skill", PERF]
        self.cli("assign", *assign, reject=True)
        self.observe(PERF, reject=True)
        self.assertEqual(self.cli("status")["event_count"], 1)
        self.cli("refresh", "--fact", "api-design", "--reason", "API confirmed")
        self.cli("assign", *assign, "--skill", GATE, reject=True)
        self.task.write_text("Use test-contract.")
        self.cli("refresh", "--reason", "Added contract check")
        self.cli("assign", *assign, reject=True)
        grant = self.cli("assign", *assign, "--skill", "test-contract")
        self.assertEqual(self.cli("status")["attempts"][grant["assignment"]], grant["dispatch_args"])

    def test_failed_observation_and_prior_evidence_cannot_clear_next_attempt(self):
        self.start("--require", PERF)
        evidence = self.root / (self.token + ".json")
        failed = self.observe(PERF, "fail")
        self.assertEqual(failed["pending"], [PERF])
        self.handoff(reject=True)
        self.observe(PERF, reject=True)
        self.cli("reopen", "--skill", PERF, "--reason", "Repaired")
        self.cli("observe", "--skill", PERF, "--verdict", "pass", "--reviewer", "new",
                 "--evidence", evidence, reject=True)
        self.observe(PERF)
        self.assertEqual(self.handoff()["pending"], [])
        self.assertEqual([e["verdict"] for e in self.cli("history")["events"] if "verdict" in e], ["fail", "pass"])

    def test_checkpoint_input_drift_and_transitive_support_on_resume(self):
        source, estimate, sentence = "verify-incremental-computation", "analyze-research-evidence", "audit-paper-claims"
        inputs = self.root / "snapshot = historical"
        inputs.write_text("first correction")
        state = self.start("--require", source, "--require", estimate, "--require", sentence, "--require", API,
                           "--support", f"{estimate}={source}", "--watch", f"{source}={inputs}")
        self.assertEqual(state["waiting"][estimate], [source])
        self.assertEqual(state["waiting"][sentence], [estimate])
        self.assertIn(source, state["next_checks"])
        self.observe(estimate, reject=True)
        before = self.token
        self.cli("checkpoint", "--skill", source, "--next", "Rebuild from the historical snapshot.")
        self.cli("checkpoint", "--skill", source, "--next", "Stale replacement", token=before, reject=True)
        resumed = self.cli("status")
        self.assertIn(source, resumed["pending"])
        self.assertTrue(resumed["checkpoints"][source]["inputs_unchanged"])
        self.handoff(reject=True)
        inputs.write_text("another correction")
        note = self.cli("status")["checkpoints"][source]
        self.assertFalse(note["inputs_unchanged"])
        self.assertNotIn("historical", note["next_check"])
        for skill in (source, estimate, sentence, API):
            self.observe(skill)
        self.assertEqual(self.handoff()["pending"], [])
        inputs.write_text("late revision with same rounded result")
        self.assertIn("Watched input changed", self.handoff(reject=True))
        self.assertEqual(self.cli("status")["ready"], [])
        refreshed = self.cli("reopen", "--skill", source, "--reason", "late revision")
        self.assertCountEqual(refreshed["pending"], [source, estimate, sentence])
        self.assertEqual(refreshed["roster"][API]["status"], "pass")
        self.assertEqual(refreshed["ready"], [source])
        for skill in (source, estimate, sentence):
            self.observe(skill)
        self.handoff()
        inputs.unlink()
        self.assertTrue(self.cli("status")["issues"])
        self.handoff(reject=True)

    def test_support_cannot_silently_drop_an_obligation(self):
        self.task.write_text("Use assess-impact.")
        self.start("--require", GATE, "--support", f"{GATE}={IMPACT}")
        self.task.write_text("Review the data.")
        new = self.cli("refresh", "--reason", "edited request")
        self.assertIn(IMPACT, new["required"])
        self.assertEqual(new["waiting"][GATE], [IMPACT])
        for edge in (f"{IMPACT}={GATE}", f"{GATE}={GATE}", f"{GATE}=unknown", "invalid"):
            self.cli("refresh", "--reason", "bad support", "--support", edge, reject=True)
        self.assertEqual(self.cli("status")["event_count"], 2)

    def test_failed_notes_and_overwriting_an_observation(self):
        self.start("--require", API, "--watch", f"{API}={self.task}")
        self.cli("checkpoint", "--skill", API, "--next", " ", reject=True)
        self.cli("checkpoint", "--skill", PERF, "--next", "not in scope", reject=True)
        self.observe(API)
        self.cli("checkpoint", "--skill", API, "--next", "new work", reject=True)
        self.assertFalse(self.handoff()["pending"])

    def test_changed_report_policy_and_stage(self):
        report = self.root / "requirements.json"
        packet = {"scope": "a" * 64, "required": [API], "reasons": {API: {}}}
        report.write_text(json.dumps(packet))
        self.start("--requirements", report)
        self.observe(API)
        self.cli("handoff", "--stage", "work", "--subject", "2" * 40, reject=True)
        self.cli("handoff", "--stage", "release", "--subject", "1" * 40, reject=True)
        report.write_text(json.dumps(dict(packet, scope="b" * 64)))
        self.handoff(reject=True)
        changed = self.cli("refresh", "--reason", "Changed verification inputs")
        self.assertEqual(changed["pending"], [API])
        self.observe(API)
        self.policy.write_text('{"version":1,"rules":[],"require_delivery":true}')
        self.handoff(reject=True)
        self.cli("refresh", "--reason", "Promoting", "--stage", "integration", reject=True)
        changed = self.cli("refresh", "--reason", "Promoting", "--stage", "integration", "--requirements", report)
        self.assertCountEqual(changed["pending"], [API, GATE])
        self.observe(API, reject=True)
        for stage, guide in (("release", "qualify-release"), ("rollout", "evaluate-canary")):
            changed = self.cli("refresh", "--stage", stage, "--reason", stage, "--requirements", report)
            self.assertIn(guide, changed["pending"])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]] if sys.argv[1:2] == ["--skills"] else None)
