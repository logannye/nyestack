"""Exercise controller-selected guide delivery using ordinary tasks and an unprotected file."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
GATE = SKILLS / "engineering-mode" / "scripts" / "skill_gate.py"
RETRY = "design-retries"
GATE_MERGE = "gate-integration"
DISK = "recover-disk-space"
PAYMENT = "The provider accepted our payment but the acknowledgment was lost."


class TaskRoutingTests(unittest.TestCase):
    """Use fresh assignments, a trusted policy with zero path rules, and actual packaged guides."""

    def setUp(self):
        """Keep task, worker checkout and controller records in separate locations."""
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.repo = self.root / "worker"
        self.repo.mkdir()
        self.policy = self.root / "trusted.json"
        self.policy.write_text(
            json.dumps({"version": 1, "rules": [], "require_delivery": True})
        )
        self.task = self.root / "task.txt"
        self.packet = self.root / "received"
        self.record = self.root / "record.json"

    def call(self, *args):
        """Use the same public CLI command a controller can run."""
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(GATE),
                "--policy",
                str(self.policy),
                *map(str, args),
            ],
            text=True,
            capture_output=True,
            timeout=10,
        )

    def ok(self, *args):
        """Check status before interpreting standard output as a packet or receipt."""
        result = self.call(*args)
        self.assertEqual(0, result.returncode, result.stderr)
        return result.stdout

    def git(self, *args):
        """Construct immutable local test revisions with no network or hooks."""
        p = subprocess.run(
            ["git", "-C", str(self.repo), *args],
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(0, p.returncode, p.stderr)
        return p.stdout.strip()

    def start_repo(self):
        """Change an unmatched path so the handoff would have no requirements from the file diff."""
        self.git("init", "-q")
        self.git("config", "user.name", "Routing test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.hooksPath", str(self.root / "no-hooks"))
        self.git("commit", "-qm", "Base", "--allow-empty")
        self.base = self.git("rev-parse", "HEAD")
        (self.repo / "note.txt").write_text("unprotected change\n")
        self.git("add", "note.txt")
        self.git("commit", "-qm", "Candidate")

    def test_ordinary_text_selects_full_guides_and_spares_editorial_requests(self):
        """Related words in examples, negatives and hypotheticals are insufficient incident evidence."""
        cases = [
            (PAYMENT, [RETRY]),
            (
                "The client timed out after sending the external request. Is it safe to retry?",
                [RETRY],
            ),
            ("The webhook retries are delivering the message twice.", [RETRY]),
            (
                "The required checks passed before the base moved. Can we accept this checkout?",
                [GATE_MERGE],
            ),
            ('The tool reported "no space left on device". Pause the build.', [DISK]),
            ("If retries fail, flag it. The worker stopped with ENOSPC.", [DISK]),
            (
                "Fix the typo and resolve the payment the provider accepted before its receipt was lost.",
                [RETRY],
            ),
            (
                PAYMENT + " CI was green before the candidate changed.",
                [RETRY, GATE_MERGE],
            ),
            ("Proofread the label that says the queue will retry tomorow.", []),
            (
                "Correct the spelling in this example: “The deployment failed. The build stopped with ENOSPC.”",
                [],
            ),
            ("If the build failed with ENOSPC, improve the error message.", []),
            (
                "We did not observe an ENOSPC warning. Check an unrelated style issue.",
                [],
            ),
            ("The request timed out before we sent the payment.", []),
            (
                "The provider never accepted the payment and there was no timeout or lost receipt.",
                [],
            ),
            ("CI is green for the current candidate.", []),
            ("Update the spelling of gate-integration in the sample message.", []),
        ]
        for prompt, expected in cases:
            with self.subTest(prompt=prompt):
                self.task.write_text(prompt)
                packet = self.ok("brief", "--task", self.task, "--ordinary")
                self.assertEqual(
                    re.findall(r"^Required guide (\S+) \(sha256 ", packet, re.M),
                    sorted(expected),
                )
                self.assertTrue(packet.endswith(prompt + "\n"))
                for name in expected:
                    self.assertIn("Task text requires " + name, packet)
                    self.assertIn((SKILLS / name / "SKILL.md").read_text(), packet)

    def test_named_directives_and_operator_requirements(self):
        """Every catalogued name can be requested directly, while a mention is insufficient."""
        index = SKILLS / "engineering-mode" / "references" / "skill-routes.json"
        # One CLI round trip exercises the same exact-name lookup for the entire catalog.
        names = sorted({"engineering-mode", *json.loads(index.read_text())})
        self.task.write_text(
            "Please apply "
            + ", ".join(names[:-1])
            + ", and "
            + names[-1]
            + " to this job."
        )
        packet = self.ok("brief", "--task", self.task, "--ordinary")
        self.assertEqual(
            re.findall(r"^Required guide (\S+) \(sha256 ", packet, re.M), names
        )
        for prompt, expected in [
            ("$gate-integration review this revision", [GATE_MERGE]),
            ("/gate-integration review this revision", [GATE_MERGE]),
            ("/gate-integration/notes.md holds the text.", []),
            ("/gate-integration.md holds the text.", []),
            (
                "Apply the gate-integration skill to the following request.",
                [GATE_MERGE],
            ),
            (
                "Use design-retries and test-contract to check our callback.",
                [RETRY, "test-contract"],
            ),
            ("Use the gate-integration skill name in the example.", []),
            ("Do not apply gate-integration. It appears only in the example.", []),
        ]:
            with self.subTest(prompt=prompt):
                self.task.write_text(prompt)
                packet = self.ok("brief", "--ordinary", "--task", self.task)
                self.assertEqual(
                    re.findall(r"^Required guide (\S+) \(sha256 ", packet, re.M),
                    sorted(expected),
                )
        self.task.write_text("Proofread the caption.")
        self.assertIn(
            "Required guide test-contract",
            self.ok("brief", "--task", self.task, "--require", "test-contract"),
        )
        self.assertNotEqual(
            0,
            self.call(
                "brief", "--ordinary", "--task", self.task, "--require", "test-contract"
            ).returncode,
        )
        self.task.write_text(PAYMENT)
        self.assertIn(
            "Required guide design-retries", self.ok("brief", "--task", self.task)
        )

    def launch(self, *selectors):
        """Dispatch a real stdin consumer and let the controller record its clean result tree."""
        runner = "import sys,pathlib; pathlib.Path(sys.argv[1]).write_bytes(sys.stdin.buffer.read())"
        return self.ok(
            "dispatch",
            "--task",
            self.task,
            "--delivery-log",
            self.record,
            "--assignment",
            "job/12",
            "--result-repo",
            self.repo,
            *selectors,
            "--",
            sys.executable,
            "-c",
            runner,
            self.packet,
        )

    def scope(self, command):
        """Select the unchanged result tree when issuing or independently verifying evidence."""
        return [
            command,
            "--repo",
            self.repo,
            "--base",
            self.base,
            "--candidate",
            "HEAD",
        ]

    def annotate(self, *names):
        """Bind author observations to the entire diff and set of guide versions at the same tree."""
        args = self.scope("trailers")
        for name in names:
            args.extend(
                [
                    "--require",
                    name,
                    "--evidence",
                    name + "=Fixture replay matched the expected decision.",
                ]
            )
        notes = self.ok(*args)
        self.git("commit", "--amend", "-qm", "Candidate\n\n" + notes.strip())

    def test_discovery_changes_dispatch_and_handoff_together(self):
        """An updated brief must add its findings without losing controller assignments."""
        self.start_repo()
        self.task.write_text("Use measure-performance to compare the builds. " + PAYMENT)
        task = ["--task", self.task, "--require", "test-contract"]
        result = json.loads(self.ok(*self.scope("requirements"), *task))
        self.assertEqual(result["required"], [RETRY, "measure-performance", "test-contract"])
        self.assertIn("task_reason", result["reasons"][RETRY])
        self.assertFalse(result["reasons"][RETRY]["assigned_by_operator"])
        self.assertTrue(result["reasons"]["test-contract"]["assigned_by_operator"])
        self.launch("--require", "test-contract")
        args = self.scope("trailers") + task
        for name in result["required"]:
            args.extend(["--evidence", name + "=Replayed the assigned control."])
        notes = self.ok(*args)
        self.git("commit", "--amend", "-qm", "Combined checks\n\n" + notes.strip())
        check = self.scope("check") + task + [
            "--head", "HEAD", "--delivery-log", self.record, "--assignment", "job/12"
        ]
        self.assertTrue(json.loads(self.ok(*check))["task_delivery_verified"])
        self.task.write_text("Use measure-performance to compare different builds. " + PAYMENT)
        stale = self.call(*check)
        self.assertEqual(stale.returncode, 2)
        self.assertIn("different task", stale.stderr)
        self.assertIn("dispatch", stale.stderr)

    def test_task_selection_and_delivery_are_separate(self):
        self.start_repo()
        self.policy.write_text(json.dumps({"version": 1, "rules": []}))
        self.task.write_text(PAYMENT)
        self.annotate(RETRY)
        args = self.scope("check") + ["--head", "HEAD", "--task", self.task]
        result = json.loads(self.ok(*args))
        self.assertEqual(result["required"], [RETRY])
        self.assertFalse(result["task_delivery_verified"])
        self.assertFalse(result["controller_delivery_verified"])

    def test_controller_and_policy_obligations_survive_an_editorial_task(self):
        self.start_repo()
        self.policy.write_text(json.dumps({"version": 1, "rules": [
            {"skill": "test-contract", "paths": ["note.txt"], "check": "handoff"}
        ]}))
        self.task.write_text("Proofread the p99 chart title.")
        result = json.loads(self.ok(*self.scope("requirements"), "--task", self.task,
                                    "--require", "verify-journey"))
        self.assertEqual(result["required"], ["test-contract", "verify-journey"])

    def test_newly_discovered_obligation_reopens_an_ordinary_handoff(self):
        self.start_repo()
        self.task.write_text("Proofread the latency and retry labels.")
        self.launch("--ordinary")
        check = self.scope("check") + [
            "--task", self.task, "--head", "HEAD", "--delivery-log", self.record,
            "--assignment", "job/12"
        ]
        self.assertEqual(json.loads(self.ok(*check))["required"], [])
        self.task.write_text("Apply measure-performance to the recorded builds.")
        missing = self.call(*check)
        self.assertEqual(missing.returncode, 2)
        self.assertIn("evidence coverage differs", missing.stderr)
        self.assertIn("measure-performance", missing.stderr)
        self.annotate("measure-performance")
        self.assertIn("incorrect guide delivery", self.call(*check).stderr)
        self.task.write_text("  ")
        self.assertIn("task is empty", self.call(*check).stderr)

    def test_strict_acceptance_requires_record_even_for_an_ordinary_change(self):
        """A controller must attest that no guides were selected when the protected policy requires delivery."""
        self.start_repo()
        self.task.write_text("Proofread a caption.")
        args = self.scope("check") + ["--head", "HEAD"]
        self.assertIn("controller's delivery record", self.call(*args).stderr)
        self.launch("--ordinary")
        output = json.loads(
            self.ok(*args, "--assignment", "job/12", "--delivery-log", self.record)
        )
        self.assertEqual(output["required"], [])
        self.assertTrue(output["controller_delivery_verified"])

    def test_strict_acceptance_requires_every_delivered_and_evidenced_guide(self):
        """An unmatched path and omitted, extra or wrong-version handoff cannot erase actual delivery."""
        self.start_repo()
        self.task.write_text(PAYMENT)
        self.launch("--require", "test-contract")
        args = self.scope("check") + [
            "--head",
            "HEAD",
            "--delivery-log",
            self.record,
            "--assignment",
            "job/12",
        ]
        self.assertEqual(
            set(json.loads(self.record.read_text())["guide_sha256"]),
            {RETRY, "test-contract"},
        )
        packet = self.packet.read_text()
        for name in [RETRY, "test-contract"]:
            self.assertIn((SKILLS / name / "SKILL.md").read_text(), packet)
        self.assertTrue(packet.endswith(PAYMENT))
        self.assertIn("missing final evidence", self.call(*args).stderr)
        self.annotate("test-contract")
        self.assertIn(RETRY, self.call(*args).stderr)
        self.annotate(RETRY, "test-contract", GATE_MERGE)
        self.assertIn("missing or incorrect guide delivery", self.call(*args).stderr)
        self.annotate(RETRY, "test-contract")
        self.assertEqual(
            json.loads(self.ok(*args))["required"], [RETRY, "test-contract"]
        )
        record = json.loads(self.record.read_text())
        record["guide_sha256"][RETRY] = "1" * 64
        self.record.write_text(json.dumps(record))
        self.assertIn("missing or incorrect guide delivery", self.call(*args).stderr)


if __name__ == "__main__":
    unittest.main()
