"""Exercise managed skill delivery and acceptance using real processes and disposable Git objects."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


GATE = (Path(__file__).resolve().parents[1] / "skills" / "engineering-mode" / "scripts" / "skill_gate.py")
GOOD_SOURCE = '''"""Render the externally visible status of a queued request."""


def render(state):
    """Keep a pending operation distinguishable from one that actually failed."""
    return "waiting" if state is None else str(state)
'''


class SkillGateTests(unittest.TestCase):
    """Keep policy, guide bytes, input tree, candidate and test observer independently controlled."""

    def setUp(self):
        """Pin a clean base in a new repository and keep the policy and test guides outside it."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "NyeStack fixture")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.hooksPath", str(self.root / "no-hooks"))
        self.guides = self.root / "trusted guides"
        self.policy = self.root / "policy.json"
        self.policy.write_text(json.dumps({"version": 1, "rules": [
            {"skill": "comment-code", "paths": ["src/*.py"], "check": "python-comments"}
        ]}))
        self.task = self.root / "task.txt"
        self.task.write_text("Update the local status formatter. Do not publish.\n")
        for skill in ["comment-code", "design-retries"]:
            entry = self.guides / skill / "SKILL.md"
            entry.parent.mkdir(parents=True)
            entry.write_text(f"---\nname: {skill}\ndescription: Local test guide.\n---\n\n"
                             f"Apply {skill} to the assigned operation.\n\nVerify final detail 379!\n")
        self.file("src/status.py", GOOD_SOURCE)
        self.file("docs/help.md", "Old help.\n")
        self.git("add", ".")
        self.base = self.commit("Start fixture")

    def git(self, *args, input_text=None):
        """Use literal Git arguments and fail immediately if constructing a fixture goes wrong."""
        proc = subprocess.run(["git", "-C", str(self.repo), *args], text=True, input=input_text,
                              capture_output=True, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout.strip()

    def file(self, name, contents):
        """Create a regular worktree file and return its path for subsequent staged changes."""
        target = self.repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents)
        return target

    def commit(self, message):
        """Commit the staged candidate, passing its exact multi-line trailer block to Git."""
        self.git("commit", "-q", "--allow-empty", "-F", "-", input_text=message + "\n")
        return self.git("rev-parse", "HEAD")

    def call(self, *args):
        """Use the public CLI with operator-controlled inputs, observing output and process status."""
        return subprocess.run([sys.executable, "-B", str(GATE), "--guides", str(self.guides),
                               "--policy", str(self.policy), *map(str, args)], capture_output=True,
                              text=True, timeout=10)

    def ok(self, *args):
        """Require successful execution before interpreting stdout as evidence."""
        proc = self.call(*args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout

    def scope(self, cmd, candidate="INDEX", base=None):
        """Build acceptance-side arguments that identify the tree being assessed independently of HEAD."""
        return [cmd, "--repo", str(self.repo), "--base", base or self.base, "--candidate", candidate]

    def note(self, *skills):
        """Ask the producer for a handoff bound to the staged content, with a check for each skill."""
        args = self.scope("trailers")
        for name in skills:
            args += ["--evidence", f"{name}=Verified purpose and observed result in fixture 379"]
        return self.ok(*args).strip()

    def dispatch(self, *selectors):
        """A tiny real worker reads stdin before writing its externally observable startup marker."""
        marker = self.root / "received.txt"
        worker = ("from pathlib import Path; import sys; "
                  "Path(sys.argv[1]).write_bytes(sys.stdin.buffer.read())")
        return self.call("dispatch", "--task", self.task, *selectors, "--", sys.executable,
                         "-B", "-c", worker, str(marker)), marker

    def test_requirements_explain_why_the_worker_cannot_skip_a_skill(self):
        """Let a contributor distinguish protected changed-path obligations from semantic assignments."""
        self.file("src/status.py", GOOD_SOURCE + "\n# Updated status context.\n")
        self.git("add", ".")
        args = self.scope("requirements") + ["--require", "design-retries"]
        result = json.loads(self.ok(*args))
        self.assertEqual(result["required"], ["comment-code", "design-retries"])
        self.assertEqual(result["reasons"]["comment-code"],
                         {"assigned_by_operator": False, "matched_checks": {"python-comments": ["src/status.py"]}})
        self.assertEqual(result["reasons"]["design-retries"], {"assigned_by_operator": True, "matched_checks": {}})

    def test_controller_record_must_cover_the_assignment_and_delivered_tree(self):
        """A protected job rejects missing or recycled delivery proof even when the author supplied good notes."""
        policy = json.loads(self.policy.read_text())
        policy["require_delivery"] = True
        self.policy.write_text(json.dumps(policy))
        self.file("src/status.py", GOOD_SOURCE + "\n# More context for the reader.\n")
        self.git("add", ".")
        notes = self.note("comment-code")
        head = self.commit("Update status documentation\n\n" + notes)
        check = self.scope("check", head) + ["--head", head]
        self.assertNotEqual(self.call(*check).returncode, 0)
        runner = [sys.executable, "-c", "import sys; assert 'Apply comment-code' in sys.stdin.read()"]
        launch = ["dispatch", "--task", self.task, "--path", "src/status.py"]
        self.assertNotEqual(self.call(*launch, "--", *runner).returncode, 0)
        log = self.root / "controller.json"
        self.ok(*launch, "--assignment", "job-19", "--result-repo", self.repo,
                "--delivery-log", log, "--", *runner)
        self.ok(*check, "--assignment", "job-19", "--delivery-log", log)
        self.assertNotEqual(self.call(*check, "--assignment", "job-20", "--delivery-log", log).returncode, 0)
        self.file("src/status.py", GOOD_SOURCE + "\n# A different output tree.\n")
        self.git("add", ".")
        head2 = self.commit("Revise status documentation\n\n" + self.note("comment-code"))
        check2 = self.scope("check", head2) + ["--head", head2, "--assignment", "job-19", "--delivery-log", log]
        self.assertNotEqual(self.call(*check2).returncode, 0)

    def test_dispatch_includes_complete_guides_before_worker_starts(self):
        """Path and semantic requirements both arrive in the first worker input, followed by the task."""
        proc, marker = self.dispatch("--path", "src/status.py", "--require", "design-retries")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        packet = marker.read_text()
        for name in ("comment-code", "design-retries"):
            body = (self.guides / name / "SKILL.md").read_text()
            self.assertEqual(packet.count(body), 1)
            self.assertLess(packet.index(body), packet.index(self.task.read_text()))

    def test_missing_or_wrong_guide_prevents_any_worker_start(self):
        """A declared obligation cannot silently turn into an ordinary task when metadata is stale."""
        entry = self.guides / "design-retries" / "SKILL.md"
        entry.unlink()
        for malformed in [None, "---\nname: some-other-skill\n---\nBody\n",
                          "---\nname: design-retries\ndescription: Test guide.\n---\n",
                          "---\nname: design-retries\nname: other\ndescription: Test guide.\n---\nBody\n"]:
            with self.subTest(malformed=malformed):
                (self.root / "received.txt").unlink(missing_ok=True)
                if malformed:
                    entry.write_text(malformed)
                proc, marker = self.dispatch("--path", "docs/help.md", "--require", "design-retries")
                self.assertNotEqual(proc.returncode, 0)
                self.assertFalse(marker.exists())

    def test_ordinary_work_starts_only_when_no_requirement_applies(self):
        """An innocent prose edit proceeds while an ordinary flag cannot waive a relevant source guide."""
        proc, marker = self.dispatch("--ordinary", "--path", "docs/help.md")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(self.task.read_text(), marker.read_text())
        self.assertNotIn("Required guide", marker.read_text())
        marker.unlink()
        for selectors in [("--ordinary", "--path", "src/status.py"),
                          ("--ordinary", "--path", "./src/status.py"),
                          ("--ordinary", "--path", "docs/../src/status.py"),
                          ("--ordinary", "--path", "/src/status.py"),
                          ("--ordinary", "--require", "design-retries"), ()]:
            with self.subTest(selectors=selectors):
                proc, marker = self.dispatch(*selectors)
                self.assertNotEqual(proc.returncode, 0)
                self.assertFalse(marker.exists())

    def test_staged_candidate_and_committed_handoff_agree(self):
        """A valid explanation and matching handoff pass even when an unrelated worktree edit exists."""
        self.file("src/status.py", GOOD_SOURCE.replace("waiting", "still waiting"))
        self.git("add", "src/status.py")
        promised = json.loads(self.ok(*self.scope("requirements")))
        self.assertEqual(promised["required"], ["comment-code"])
        head = self.commit("Make status clearer\n\n" + self.note("comment-code"))
        self.file("src/status.py", "raise AssertionError('uncommitted source must be ignored')\n")
        result = json.loads(self.ok(*self.scope("check", head), "--head", head))
        self.assertEqual(result["scope"], promised["scope"])
        self.assertEqual(result["candidate_tree"], self.git("rev-parse", f"{head}^{{tree}}"))
        self.assertIn("python-comments", result["observations"])

    def test_missing_wrong_and_stale_receipts_never_clear_a_changed_source(self):
        """An attractive narrative, another skill, or an older source delta cannot clear the gate."""
        self.file("src/status.py", GOOD_SOURCE + "\n# One change.\n")
        self.git("add", "src/status.py")
        original_note = self.note("comment-code")
        for msg in ["Used comment-code and all checks passed.",
                    "Wrong specialist\n\n" + original_note.replace("NyeStack-Use: comment-code ",
                                                                    "NyeStack-Use: design-retries "),
                    "Conflicting receipts\n\n" + original_note + "\n" + original_note.splitlines()[-1]]:
            with self.subTest(msg=msg[:25]):
                head = self.commit(msg)
                check = self.call(*self.scope("check", head), "--head", head)
                self.assertNotEqual(check.returncode, 0)
        self.file("src/status.py", GOOD_SOURCE + "\n# Different change.\n")
        self.git("add", ".")
        head = self.commit("Stale receipt\n\n" + original_note)
        self.assertNotEqual(self.call(*self.scope("check", head), "--head", head).returncode, 0)

    def test_changed_guide_bytes_invalidate_existing_handoff(self):
        """The handoff cannot attest to different trusted instructions published under the same name."""
        self.file("src/status.py", GOOD_SOURCE + "\n# Pinned inputs.\n")
        self.git("add", ".")
        head = self.commit("Confirm observation\n\n" + self.note("comment-code"))
        check = [*self.scope("check", head), "--head", head]
        self.ok(*check)
        entry = self.guides / "comment-code" / "SKILL.md"
        entry.write_text(entry.read_text() + "\nCheck one more case.\n")
        self.assertNotEqual(self.call(*check).returncode, 0)

    def test_receipt_cannot_waive_missing_or_placeholder_python_explanations(self):
        """Reject a missing purpose on a private nested async function and obvious placeholder text."""
        cases = [("missing", ""), ("placeholder", '"""..."""'), ("repeated name", '"""_read."""')]
        for label, doc in cases:
            with self.subTest(label=label):
                self.file("src/status.py", GOOD_SOURCE + '\n\ndef refresh():\n    """Refresh the stored status."""\n'
                          + "    async def _read():\n" + (f"        {doc}\n" if doc else "")
                          + "        return 1\n    return _read\n")
                self.git("add", ".")
                head = self.commit("Verify selected skill\n\n" + self.note("comment-code"))
                proc = self.call(*self.scope("check", head), "--head", head)
                self.assertNotEqual(proc.returncode, 0, proc.stdout)
                self.assertIn("_read", proc.stderr)

    def test_adjacent_explanations_are_valid_and_interpreter_directives_are_not(self):
        """A readable header and a comment on a decorated function are legitimate docstring alternatives."""
        header = "# Preserve replay semantics for saved statuses.\n"
        purpose = "# Normalize missing state so a caller can distinguish it from a rejection.\n"
        annotations = "@staticmethod\ndef render(state):\n    return str(state)\n"
        for contents, accepted in [
            (header + "\n" + purpose + annotations, True),
            ("#!/usr/bin/env python3\n# SPDX-License-Identifier: MIT\n" + annotations, False),
            (header + "\n# noqa: D103\n" + annotations, False),
        ]:
            with self.subTest(contents=contents[:70]):
                self.file("src/status.py", contents)
                self.git("add", ".")
                head = self.commit("Apply local style\n\n" + self.note("comment-code"))
                proc = self.call(*self.scope("check", head), "--head", head)
                self.assertEqual(proc.returncode == 0, accepted, proc.stdout + proc.stderr)

    def test_deleted_and_renamed_source_keep_its_required_skill(self):
        """Both sides of a rename and source deletions remain in the diff even without a new Python blob."""
        self.git("mv", "src/status.py", "docs/retired.md")
        details = json.loads(self.ok(*self.scope("requirements")))
        self.assertEqual(details["required"], ["comment-code"])
        head = self.commit("Move out of the distribution\n\n" + self.note("comment-code"))
        result = json.loads(self.ok(*self.scope("check", head), "--head", head))
        self.assertIn("python-comments", result["observations"])
        self.git("mv", "docs/help.md", "src/new.py")
        head = self.commit("Rename prose into code")
        result = self.call(*self.scope("check", head), "--head", head)
        self.assertNotEqual(result.returncode, 0)

    def test_actual_combined_candidate_carries_unmodified_delta_across_unrelated_base_change(self):
        """Keep healthy base advances green but refuse old merge candidates and unrelated PR heads."""
        self.file("src/status.py", GOOD_SOURCE.replace("waiting", "checking"))
        self.git("add", ".")
        head = self.commit("Implement change\n\n" + self.note("comment-code"))
        old_head = json.loads(self.ok(*self.scope("check", head), "--head", head))
        self.git("checkout", "-q", "--detach", self.base)
        self.file("docs/help.md", "Base documentation advanced.\n")
        self.git("add", ".")
        moved = self.commit("Unrelated documentation change")
        self.git("merge", "-q", "--no-ff", "-m", "Integrate changes", head)
        combined = self.git("rev-parse", "HEAD")
        fresh = json.loads(self.ok(*self.scope("check", combined, moved), "--head", head))
        self.assertEqual(fresh["scope"], old_head["scope"])
        self.assertNotEqual(fresh["candidate_tree"], old_head["candidate_tree"])
        for tip, base, claimed_head in [(head, moved, head), (combined, self.base, head), (combined, moved, self.base)]:
            with self.subTest(tip=tip, base=base, claimed_head=claimed_head):
                proc = self.call(*self.scope("check", tip, base), "--head", claimed_head)
                self.assertNotEqual(proc.returncode, 0)

    def test_protected_package_policy_requires_all_guides_for_shared_helper(self):
        """One helper edit activates three shipped obligations; an unrelated example can stay narrow."""
        release = GATE.parents[3]
        self.policy = release / ".nyestack" / "skill-policy.json"
        self.guides = release / "skills"
        for path, names in [
            ("skills/engineering-mode/scripts/worker helper.py", ["comment-code", "qualify-release", "test-contract"]),
            ("examples/fleet/fixture.py", ["comment-code"]),
            ("README.md", ["qualify-release"]),
            (".github/nyestack-skill-workflow-policy.json", ["test-contract"]),
            ("skills/verify-contracts/references/lean/Reserve.lean", ["comment-code", "qualify-release", "verify-contracts"]),
            ("skills/verify-protocol/references/tlc/Fenced.cfg", ["qualify-release", "verify-protocol"]),
            (".github/workflows/formal-examples.yml", ["verify-contracts", "verify-protocol"]),
            ("docs/spelling.md", []),
        ]:
            with self.subTest(path=path):
                self.file(path, "a fixture\n")
                self.git("add", path)
                actual = json.loads(self.ok(*self.scope("requirements")))
                self.assertEqual(actual["required"], names)
                self.git("reset", "-q", "HEAD", "--", path)

    def test_event_policy_allows_only_the_reviewed_workflow(self):
        """The base verifier needs a privileged event. A wildcard would also permit future workflows."""
        release = GATE.parents[3]
        workflow = ".github/workflows/skill-evidence.yml"
        policy = json.loads((release / ".github/nyestack-skill-workflow-policy.json").read_text())
        self.assertTrue((release / workflow).is_file())
        self.assertEqual(policy["enforcement"], "active")
        self.assertEqual(policy["conditions"], {"workflow_path": {"include": [workflow], "exclude": []}})
        self.assertEqual(policy["rules"], [{
            "type": "restrict_action_events", "parameters": {"allowed_events": ["pull_request_target"]}
        }])

    def test_protected_catalog_and_route_checks_independently_observe_candidate_blobs(self):
        """Complete trailers cannot cover for a missing README skill or a route index that drops it."""
        release = GATE.parents[3]
        self.policy = release / ".nyestack" / "skill-policy.json"
        self.guides = release / "skills"
        names = ["engineering-mode", "example"]
        for name in names:
            self.file(f"skills/{name}/SKILL.md", f"---\nname: {name}\n---\nExample purpose.\n")
        readme = "collection of 2 skills\n" + "".join(
            f"| [{name}](skills/{name}/SKILL.md) | A skill. |\n" for name in names
        )
        route = "skills/engineering-mode/references/skill-routes.json"
        idx = {"example": {"when": "A caller needs an example.", "evidence": "A replay.", "distinguish": "One case."}}
        for label, doc, rows, allowed in [
            ("all listed", readme, idx, True),
            ("route lost", readme, {}, False),
            ("readme lost", readme.splitlines()[0] + "\n", idx, False),
        ]:
            with self.subTest(label=label):
                self.file("README.md", doc)
                self.file(route, json.dumps(rows))
                self.git("add", ".")
                head = self.commit("Check distribution\n\n" + self.note("qualify-release", "test-contract"))
                accepted = self.call(*self.scope("check", head), "--head", head)
                self.assertEqual(accepted.returncode == 0, allowed, accepted.stdout + accepted.stderr)
                if allowed:
                    observed = json.loads(accepted.stdout)["observations"]
                    self.assertEqual(set(observed), {"route-index", "skill-catalog"})

    def test_semantic_assignment_on_unmatched_paths_is_mandatory(self):
        """An assigned recovery decision keeps its skill even when the change only touches documentation."""
        self.file("docs/help.md", "Describe the lost acknowledgment.\n")
        self.git("add", ".")
        head = self.commit("Explain recovery")
        result = json.loads(self.ok(*self.scope("check", head), "--head", head))
        self.assertEqual(result["required"], [])
        check = self.call(*self.scope("check", head), "--head", head, "--require", "design-retries")
        self.assertNotEqual(check.returncode, 0)
        args = [*self.scope("trailers"), "--require", "design-retries", "--evidence",
                "design-retries=One receipt observed at the test recipient"]
        head = self.commit("Supply recovery observations\n\n" + self.ok(*args).strip())
        accepted = json.loads(self.ok(*self.scope("check", head), "--head", head, "--require", "design-retries"))
        self.assertEqual(accepted["required"], ["design-retries"])
        # A worker-discovered condition on the head stays visible to CI without changing protected path rules.
        inferred = json.loads(self.ok(*self.scope("check", head), "--head", head))
        self.assertEqual(inferred["required"], accepted["required"])


if __name__ == "__main__":
    unittest.main()
