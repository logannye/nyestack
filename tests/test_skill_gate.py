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
            {"skill": "enforce-lint-rules", "paths": ["src/*.py"], "check": "python-lint"}
        ]}))
        self.task = self.root / "task.txt"
        self.task.write_text("Update the local status formatter. Do not publish.\n")
        for skill in ["design-retries", "enforce-lint-rules"]:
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
        self.assertEqual(result["required"], ["design-retries", "enforce-lint-rules"])
        self.assertEqual(result["reasons"]["enforce-lint-rules"],
                         {"assigned_by_operator": False, "matched_checks": {"python-lint": ["src/status.py"]}})
        self.assertEqual(result["reasons"]["design-retries"], {"assigned_by_operator": True, "matched_checks": {}})

    def test_controller_record_must_cover_the_assignment_and_delivered_tree(self):
        """A protected job rejects missing or recycled delivery proof even when the author supplied good notes."""
        policy = json.loads(self.policy.read_text())
        policy["require_delivery"] = True
        self.policy.write_text(json.dumps(policy))
        self.file("src/status.py", GOOD_SOURCE + "\n# More context for the reader.\n")
        self.git("add", ".")
        notes = self.note("enforce-lint-rules")
        head = self.commit("Update status documentation\n\n" + notes)
        check = self.scope("check", head) + ["--head", head]
        self.assertNotEqual(self.call(*check).returncode, 0)
        runner = [sys.executable, "-c", "import sys; assert 'Apply enforce-lint-rules' in sys.stdin.read()"]
        launch = ["dispatch", "--task", self.task, "--path", "src/status.py"]
        self.assertNotEqual(self.call(*launch, "--", *runner).returncode, 0)
        log = self.root / "controller.json"
        self.ok(*launch, "--assignment", "job-19", "--result-repo", self.repo,
                "--delivery-log", log, "--", *runner)
        self.ok(*check, "--assignment", "job-19", "--delivery-log", log)
        self.assertNotEqual(self.call(*check, "--assignment", "job-20", "--delivery-log", log).returncode, 0)
        self.file("src/status.py", GOOD_SOURCE + "\n# A different output tree.\n")
        self.git("add", ".")
        head2 = self.commit("Revise status documentation\n\n" + self.note("enforce-lint-rules"))
        check2 = self.scope("check", head2) + ["--head", head2, "--assignment", "job-19", "--delivery-log", log]
        self.assertNotEqual(self.call(*check2).returncode, 0)

    def test_dispatch_includes_complete_guides_before_worker_starts(self):
        """Path and semantic requirements both arrive in the first worker input, followed by the task."""
        proc, marker = self.dispatch("--path", "src/status.py", "--require", "design-retries")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        packet = marker.read_text()
        for name in ("enforce-lint-rules", "design-retries"):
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
        """Check the committed bytes even when a worker has changed its local file again."""
        self.file("src/status.py", GOOD_SOURCE.replace("waiting", "still waiting"))
        self.git("add", "src/status.py")
        promised = json.loads(self.ok(*self.scope("requirements")))
        self.assertEqual(promised["required"], ["enforce-lint-rules"])
        head = self.commit("Make status clearer\n\n" + self.note("enforce-lint-rules"))
        self.file("src/status.py", "raise AssertionError('uncommitted source must be ignored')\n")
        result = json.loads(self.ok(*self.scope("check", head), "--head", head))
        self.assertEqual(result["scope"], promised["scope"])
        self.assertEqual(result["candidate_tree"], self.git("rev-parse", f"{head}^{{tree}}"))
        self.assertIn("python-lint", result["observations"])

    def test_missing_wrong_and_stale_receipts_never_clear_a_changed_source(self):
        """An attractive narrative, another skill, or an older source delta cannot clear the gate."""
        self.file("src/status.py", GOOD_SOURCE + "\n# One change.\n")
        self.git("add", "src/status.py")
        original_note = self.note("enforce-lint-rules")
        for msg in ["Used enforce-lint-rules and all checks passed.",
                    "Wrong specialist\n\n" + original_note.replace("NyeStack-Use: enforce-lint-rules ",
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
        head = self.commit("Confirm observation\n\n" + self.note("enforce-lint-rules"))
        check = [*self.scope("check", head), "--head", head]
        self.ok(*check)
        entry = self.guides / "enforce-lint-rules" / "SKILL.md"
        entry.write_text(entry.read_text() + "\nCheck one more case.\n")
        self.assertNotEqual(self.call(*check).returncode, 0)

    def test_local_and_protected_lint_agree_on_bytes_and_never_execute_the_candidate(self):
        marker = self.root / "SHOULD_NOT_EXIST"
        source = (f"from pathlib import Path\nPath({str(marker)!r}).touch()\n"
                  "def run(items=[]):\n    try:\n        return len(items)\n    except:\n        return 0\n")
        path = self.file("src/status.py", source)
        cli = [sys.executable, "-B", str(GATE.with_name("lint_source.py")), "--", "src/status.py"]
        local = subprocess.run(cli, cwd=self.repo, text=True, capture_output=True, timeout=10)
        self.assertEqual(local.returncode, 1, local.stdout + local.stderr)
        self.assertIn("src/status.py:3:15: NYE002", local.stderr)
        self.assertIn("src/status.py:6:5: NYE001", local.stderr)
        self.git("add", ".")
        bad = self.commit("Attest to the checks\n\n" + self.note("enforce-lint-rules"))
        path.write_text("def run(items=()):\n    return len(items)\n")
        subprocess.run(cli, cwd=self.repo, capture_output=True, check=True)
        refused = self.call(*self.scope("check", bad), "--head", bad)
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual(refused.stderr.removeprefix("Skill gate refused:").strip(), local.stderr.strip())
        self.assertFalse(marker.exists())
        self.git("add", ".")
        good = self.commit("Keep calls isolated\n\n" + self.note("enforce-lint-rules"))
        report = json.loads(self.ok(*self.scope("check", good), "--head", good))
        self.assertIn("python-lint", report["observations"])
        self.assertNotIn("python-comments", report["observations"])

    def test_old_comment_policy_remains_available_only_by_explicit_selection(self):
        self.policy.write_text(json.dumps({"version": 1, "rules": [
            {"skill": "comment-code", "paths": ["src/*.py"], "check": "python-comments"}
        ]}))
        current = self.guides / "enforce-lint-rules"
        (current / "SKILL.md").unlink()
        current.rmdir()
        guide = self.guides / "comment-code" / "SKILL.md"
        guide.parent.mkdir()
        guide.write_text("---\nname: comment-code\n---\nLegacy compatibility only.\n")
        self.file("src/status.py", "def run():\n    return 1\n")
        self.git("add", ".")
        head = self.commit("Try the old policy\n\n" + self.note("comment-code"))
        refused = self.call(*self.scope("check", head), "--head", head)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("explain <module>", refused.stderr)
        self.file("src/status.py", GOOD_SOURCE.replace("waiting", "ready"))
        self.git("add", ".")
        head = self.commit("Satisfy legacy policy\n\n" + self.note("comment-code"))
        report = json.loads(self.ok(*self.scope("check", head), "--head", head))
        self.assertIn("python-comments", report["observations"])

    def test_compatibility_assignment_delivers_each_skill_once_and_binds_both_to_strict_handoff(self):
        old, new = "comment-code", "enforce-lint-rules"
        entry = self.guides / old / "SKILL.md"
        entry.parent.mkdir()
        entry.write_text("---\nname: comment-code\n---\nHistorical name; apply the current lint guide.\n")
        self.policy.write_text(json.dumps({"version": 1, "rules": [], "require_delivery": True}))
        self.task.write_text("Apply the comment-code skill to the change.")
        packet = self.ok("brief", "--task", self.task, "--require", new)
        for name in (old, new):
            self.assertEqual(packet.count((self.guides / name / "SKILL.md").read_text()), 1)
        self.task.write_text("Implement the small change.")
        canonical = self.ok("brief", "--task", self.task, "--require", new)
        self.assertNotIn("Required guide comment-code", canonical)
        self.file("docs/help.md", "Clarify the response.\n")
        self.git("add", ".")
        log = self.root / "controller.json"
        note_cmd = [*self.scope("trailers"), "--require", old]
        incomplete = self.call(*note_cmd, "--evidence", f"{old}=Checked original scope")
        self.assertNotEqual(incomplete.returncode, 0)
        self.assertIn(new, incomplete.stderr)
        notes = self.ok(*note_cmd, "--evidence", f"{old}=Resolved compatibility guide",
                        "--evidence", f"{new}=Current working-tree lint passed")
        head = self.commit("Update help\n\n" + notes)
        self.ok("dispatch", "--task", self.task, "--require", old, "--assignment", "compat-1",
                "--result-repo", self.repo, "--delivery-log", log, "--", sys.executable, "-c",
                "import sys; assert 'Required guide enforce-lint-rules' in sys.stdin.read()")
        self.assertEqual(set(json.loads(log.read_text())["guide_sha256"]), {old, new})
        result = json.loads(self.ok(*self.scope("check", head), "--head", head, "--require", old,
                                    "--assignment", "compat-1", "--delivery-log", log))
        self.assertEqual(result["required"], [old, new])

    def test_deleted_and_renamed_source_keep_its_required_skill(self):
        """Both sides of a rename and source deletions remain in the diff even without a new Python blob."""
        self.git("mv", "src/status.py", "docs/retired.md")
        details = json.loads(self.ok(*self.scope("requirements")))
        self.assertEqual(details["required"], ["enforce-lint-rules"])
        head = self.commit("Move out of the distribution\n\n" + self.note("enforce-lint-rules"))
        result = json.loads(self.ok(*self.scope("check", head), "--head", head))
        self.assertIn("python-lint", result["observations"])
        self.git("mv", "docs/help.md", "src/new.py")
        head = self.commit("Rename prose into code")
        result = self.call(*self.scope("check", head), "--head", head)
        self.assertNotEqual(result.returncode, 0)

    def test_actual_combined_candidate_carries_unmodified_delta_across_unrelated_base_change(self):
        """Keep healthy base advances green but refuse old merge candidates and unrelated PR heads."""
        self.file("src/status.py", GOOD_SOURCE.replace("waiting", "checking"))
        self.git("add", ".")
        head = self.commit("Implement change\n\n" + self.note("enforce-lint-rules"))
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
            ("skills/qualify-agent-workflows/scripts/live_trials.py",
             ["enforce-lint-rules", "qualify-agent-workflows", "qualify-release"]),
            ("skills/qualify-agent-workflows/scripts/route_trials.py",
             ["enforce-lint-rules", "qualify-agent-workflows", "qualify-release"]),
            ("skills/engineering-mode/scripts/session.py",
             ["enforce-lint-rules", "qualify-agent-workflows", "qualify-release", "test-contract", "verify-protocol"]),
            ("skills/engineering-mode/scripts/session_store.py",
             ["enforce-lint-rules", "qualify-agent-workflows", "qualify-release", "test-contract",
              "verify-failure-atomicity", "verify-protocol"]),
            ("skills/engineering-mode/scripts/route.py",
             ["enforce-lint-rules", "qualify-agent-workflows", "qualify-release", "test-contract"]),
            ("skills/engineering-mode/references/decision-registry.json",
             ["qualify-agent-workflows", "qualify-release"]),
            ("tests/routing/cases.json", ["qualify-agent-workflows", "test-contract"]),
            ("tests/test_workflow_trials.py", ["qualify-agent-workflows"]),
            ("skills/engineering-mode/scripts/science.py",
             ["certify-results", "enforce-lint-rules", "qualify-release", "test-contract"]),
            ("skills/formalize-mathematics/scripts/export_lean.py",
             ["enforce-lint-rules", "formalize-mathematics", "qualify-release", "verify-contracts"]),
            ("skills/engineering-mode/scripts/worker helper.py", ["enforce-lint-rules", "qualify-release", "test-contract"]),
            ("examples/fleet/fixture.py", ["enforce-lint-rules"]),
            ("skills/calibrate-lattice-models/scripts/match.py",
             ["calibrate-lattice-models", "enforce-lint-rules", "qualify-release"]),
            ("skills/audit-fermion-algebra/scripts/fermions.py",
             ["audit-fermion-algebra", "enforce-lint-rules", "qualify-release"]),
            ("skills/check-field-reconstruction/scripts/reflection.py",
             ["check-field-reconstruction", "enforce-lint-rules", "qualify-release"]),
            ("skills/identify-quantum-subsystems/scripts/subsystems.py",
             ["enforce-lint-rules", "identify-quantum-subsystems", "qualify-release"]),
            ("skills/calibrate-lattice-models/scripts/one_link.py",
             ["analyze-quantum-spectra", "audit-fermion-algebra", "calibrate-lattice-models",
              "check-field-reconstruction", "enforce-lint-rules", "identify-quantum-subsystems",
              "prove-uniform-bounds", "qualify-release"]),
            ("skills/control-renormalization-flows/scripts/flow.py",
             ["control-renormalization-flows", "enforce-lint-rules", "qualify-release"]),
            ("skills/control-renormalization-flows/references/Flow.lean",
             ["control-renormalization-flows", "enforce-lint-rules", "qualify-release", "verify-contracts"]),
            ("skills/establish-continuum-limits/scripts/limit.py",
             ["enforce-lint-rules", "establish-continuum-limits", "qualify-release"]),
            ("skills/establish-continuum-limits/references/Tail.lean",
             ["enforce-lint-rules", "establish-continuum-limits", "qualify-release", "verify-contracts"]),
            ("skills/test-emergent-geometry/scripts/geometry.py",
             ["enforce-lint-rules", "qualify-release", "test-emergent-geometry"]),
            ("skills/test-emergent-geometry/references/Metric.lean",
             ["enforce-lint-rules", "qualify-release", "test-emergent-geometry", "verify-contracts"]),
            ("skills/establish-continuum-limits/scripts/three_states.py",
             ["control-renormalization-flows", "enforce-lint-rules", "establish-continuum-limits",
              "qualify-release", "test-emergent-geometry"]),
            ("tests/check_physics_limits.py",
             ["control-renormalization-flows", "establish-continuum-limits",
              "test-emergent-geometry", "verify-contracts"]),
            ("skills/prove-uniform-bounds/scripts/bounds.py",
             ["enforce-lint-rules", "prove-uniform-bounds", "qualify-release"]),
            ("skills/analyze-quantum-spectra/scripts/spectrum.py",
             ["analyze-quantum-spectra", "enforce-lint-rules", "qualify-release"]),
            ("skills/engineering-mode/references/spectral-weight.md",
             ["analyze-quantum-spectra", "prove-uniform-bounds", "qualify-release"]),
            ("tests/test_spectral_weight.py", ["analyze-quantum-spectra", "prove-uniform-bounds"]),
            ("README.md", ["qualify-release"]),
            (".github/nyestack-skill-workflow-policy.json", ["test-contract"]),
            ("skills/verify-contracts/references/lean/Reserve.lean", ["enforce-lint-rules", "qualify-release", "verify-contracts"]),
            ("skills/verify-protocol/references/tlc/Fenced.cfg", ["qualify-release", "verify-protocol"]),
            (".github/workflows/formal-examples.yml", ["verify-contracts", "verify-protocol"]),
            ("examples/verification/formal/Plan.tla", ["enforce-lint-rules", "verify-protocol"]),
            ("examples/verification/formal/Acceptance.lean", ["enforce-lint-rules", "verify-contracts"]),
            ("examples/verification/runtime/replay.py", ["enforce-lint-rules", "verify-journey"]),
            ("tests/check_gate_correspondence.py", ["verify-contracts", "verify-protocol"]),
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
                notes = self.note("qualify-release", "test-contract", "qualify-agent-workflows")
                head = self.commit("Check distribution\n\n" + notes)
                accepted = self.call(*self.scope("check", head), "--head", head)
                self.assertEqual(accepted.returncode == 0, allowed, accepted.stdout + accepted.stderr)
                if allowed:
                    observed = json.loads(accepted.stdout)["observations"]
                    self.assertEqual(set(observed), {"route-index", "skill-catalog", "handoff"})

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
