"""Run the installed verification interface in a disposable Git consumer."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts/verification_gate.py"
BASE_RULE = {"id": "save", "paths": ["src/*"], "skills": ["verify-journey"], "stages": {
    "merge": [{"id": "readback", "issuer": "acceptance"}, {"id": "behavior", "issuer": "public-driver"}],
    "rollout": [{"id": "readback", "issuer": "canary"}]}}
EXTRA_RULE = {"id": "lease", "paths": ["protocol/*"], "skills": ["verify-protocol"],
              "stages": {"merge": [{"id": "order", "issuer": "tlc"}]}}


class VerificationGateTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.tmp = Path(scratch.name)
        self.repo = self.tmp / "consumer"
        self.repo.mkdir()
        self.env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_AUTHOR_NAME": "Test runner", "GIT_AUTHOR_EMAIL": "tests@localhost",
                    "GIT_COMMITTER_NAME": "Test runner", "GIT_COMMITTER_EMAIL": "tests@localhost"}
        self.git("init", "-q")
        self.policy = self.repo / ".nyestack" / "guarantees.json"
        self.policy.parent.mkdir()
        self.policy.write_text(json.dumps({"version": 1, "guarantees": [BASE_RULE, EXTRA_RULE]}))
        src = self.repo / "src" / "deep"
        src.mkdir(parents=True)
        self.source = src / "tracked file.py"
        self.source.write_text("print(10)\n")
        self.base = self.commit("trusted base")
        self.context = self.tmp / "context.json"
        self.config = {"target": "example/app:main", "generation": 7, "config_sha256": "d" * 64}
        self.write_context()
        self.doc = self.repo / "guide"
        self.doc.write_text("first branch\n")
        self.head = self.commit("documentation")
        self.candidate = self.head

    def write_context(self):
        self.context.write_text(json.dumps(self.config))

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], env=self.env, text=True).strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def remove_protected(self):
        self.git("checkout", "--detach", "-q", self.base)
        self.source.unlink()
        self.head = self.commit("remove source")
        self.candidate = self.git("commit-tree", f"{self.head}^{{tree}}", "-p", self.base, "-p", self.head,
                                  "-m", "combined candidate")

    def cli(self, verb, *extra, stage="merge", code=0, repo=None):
        p = subprocess.run([sys.executable, "-B", str(TOOL), verb, "--repo", str(repo or self.repo),
                            "--base", self.base, "--head", self.head, "--candidate", self.candidate,
                            "--stage", stage, "--context", str(self.context), *extra], env=self.env, text=True,
                           capture_output=True, cwd=self.tmp, timeout=12)
        self.assertEqual(p.returncode, code, (p.stdout, p.stderr))
        if code == 2:
            self.assertIn("NYE-VERIFY-001", p.stderr)
            return p.stderr
        return json.loads(p.stdout)

    def receipt(self, plan, check, issuer, guarantee="save", **changes):
        path = self.tmp / f"receipt-{check}.json"
        path.write_text(json.dumps({"version": 1, "plan_sha256": plan["plan_sha256"], "guarantee": guarantee,
                                    "check": check, "issuer": issuer, "status": "pass",
                                    "evidence_sha256": hashlib.sha256(b"observation").hexdigest(), **changes}))
        return str(path)

    def test_integration_combines_current_plan_task_operator_and_path_obligations(self):
        self.remove_protected()
        policy = self.tmp / "paths.json"
        policy.write_text(json.dumps({"version": 1, "rules": [
            {"paths": ["src/*"], "skill": "assess-impact", "check": "handoff"}]}))
        task = self.tmp / "review.txt"
        task.write_text("Use challenge-change to check the combined result.")
        extra = ["--require-guarantee", "lease"]
        expected = ["assess-impact", "challenge-change", "test-contract", "verify-journey", "verify-protocol"]

        def run(verb, *additional, code=0):
            process = subprocess.run([
                sys.executable, "-IB", TOOL.with_name("skill_gate.py"), "--policy", policy, verb,
                "--repo", self.repo, "--base", self.base, "--candidate", self.candidate,
                "--head", self.head, "--stage", "merge", "--context", self.context,
                "--task", task, "--require", "test-contract", *additional,
            ], cwd=self.tmp, env=self.env, capture_output=True, text=True, timeout=12)
            self.assertEqual(process.returncode, code, (process.stdout, process.stderr))
            return process.stderr if code else process.stdout

        plan = self.cli("plan", *extra)
        selected = json.loads(run("requirements", *extra))
        self.assertEqual(selected["required"], expected)
        self.assertEqual(selected["plan_sha256"], plan["plan_sha256"])
        self.assertEqual(selected["reasons"]["verify-protocol"]["verification_stage"], "merge")
        self.assertIn("verify-protocol", run("trailers", *extra, code=2))
        observations = [item for name in expected for item in ("--evidence", f"{name}=Replayed the fixture.")]
        notes = run("trailers", *extra, *observations)
        self.git("commit", "--amend", "-qm", "Combined checks\n\n" + notes.strip())
        self.head = self.git("rev-parse", "HEAD")
        self.candidate = self.git("commit-tree", f"{self.head}^{{tree}}", "-p", self.base, "-p", self.head,
                                  "-m", "combined handoff")
        handoff = json.loads(run("check", *extra))
        current = self.cli("plan", *extra)
        self.assertEqual(handoff["required"], expected)
        self.assertEqual(handoff["plan_sha256"], current["plan_sha256"])
        self.assertNotEqual(handoff["plan_sha256"], plan["plan_sha256"])
        self.assertNotIn("verdict", handoff)
        self.assertEqual(self.cli("verify", *extra, code=1)["verdict"], "hold")

        omitted = run("trailers", *observations[:-2])
        self.git("commit", "--amend", "-qm", "Earlier assignment\n\n" + omitted.strip())
        self.head = self.candidate = self.git("rev-parse", "HEAD")
        rejected = run("check", *extra, code=2)
        self.assertIn("evidence coverage differs", rejected)
        self.assertIn("verify-protocol", rejected)
        self.assertIn("--require-guarantee", run("requirements", "--require-guarantee", "unknown", code=2))

    def test_controller_inputs_are_singletons_and_proof_observations_can_repeat(self):
        for tool, flags, option in [
            (TOOL, ["plan"], "--context"), (TOOL, ["verify"], "--candidate"),
            (TOOL, ["plan"], "--stage"), (TOOL, ["verify"], "--repo"),
            (TOOL.with_name("skill_gate.py"), [], "--policy"),
            (TOOL.with_name("skill_gate.py"), ["--policy", "x", "check"], "--assignment"),
            (TOOL.with_name("skill_gate.py"), ["--policy", "x", "check"], "--delivery-log"),
            (TOOL.with_name("verify_repository_lint.py"), [], "--target"),
        ]:
            with self.subTest(tool=tool.name, option=option):
                proc = subprocess.run([sys.executable, "-IB", tool, *flags, option, "merge", option + "=merge"],
                                      env=self.env, text=True, capture_output=True, timeout=10)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("NYE-INPUT-001 repeated " + option, proc.stderr)
        self.assertEqual(len(self.cli("plan", "--require-guarantee", "save",
                                      "--require-guarantee", "lease")["obligations"]), 3)

    def test_real_merge_deletion_and_independent_complete_in_any_order(self):
        self.remove_protected()
        plan = self.cli("plan")
        self.assertEqual(plan["subject"], {"base": self.base, "candidate": self.candidate, "head": self.head,
                                           "tree": self.git("rev-parse", f"{self.candidate}^{{tree}}")})
        self.assertEqual(plan["selected"], [{"guarantee": "save", "assigned": False,
                                            "changed_paths": ["src/deep/tracked file.py"]}])
        self.assertEqual(plan["skills"], ["verify-journey"])
        a, b = self.receipt(plan, "readback", "acceptance"), self.receipt(plan, "behavior", "public-driver")
        self.assertEqual(self.cli("verify", "--receipt", b, "--receipt", a)["verdict"], "pass")
        self.assertEqual(self.cli("verify", "--receipt", a, "--receipt", b)["verdict"], "pass")
        self.assertIn("missing", str(self.cli("verify", "--receipt", a, code=1)))
        self.assertIn("duplicate", str(self.cli("verify", "--receipt", a, "--receipt", b, "--receipt", a, code=1)))
        for status in ("unknown", "fail"):
            self.receipt(plan, "readback", "acceptance", status=status)
            self.assertIn(status, str(self.cli("verify", "--receipt", a, "--receipt", b, code=1)))

    def test_assignment_is_additive_and_previous_receipt_cannot_clear_strengthened_plan(self):
        self.remove_protected()
        original = self.cli("plan")
        a = self.receipt(original, "readback", "acceptance")
        b = self.receipt(original, "behavior", "public-driver")
        extra = ("--require-guarantee", "lease")
        enlarged = self.cli("plan", *extra)
        self.assertNotEqual(enlarged["plan_sha256"], original["plan_sha256"])
        self.assertEqual({r["check"] for r in enlarged["obligations"]}, {"readback", "behavior", "order"})
        ctr = self.receipt(enlarged, "order", "tlc", guarantee="lease")
        self.assertIn("stale", str(self.cli("verify", *extra, "--receipt", a, "--receipt", b, "--receipt", ctr, code=1)))
        self.receipt(enlarged, "readback", "acceptance")
        self.receipt(enlarged, "behavior", "public-driver")
        self.assertEqual(self.cli("verify", *extra, "--receipt", b, "--receipt", a, "--receipt", ctr)["verdict"], "pass")

    def test_scope_and_protected_inputs_in_linked_worktree(self):
        linked = self.tmp / "linked"
        self.git("worktree", "add", "-q", "--detach", str(linked), self.head)
        self.assertTrue((linked / ".git").is_file())
        self.assertEqual(self.cli("verify", code=3, repo=linked)["verdict"], "not-applicable")
        self.assertIn("--require-guarantee", self.cli("plan", "--require-guarantee", "invented", code=2))
        self.remove_protected()
        self.policy.write_text('{"version":1,"guarantees":[]}')
        self.head = self.commit("candidate attempts to discard the policy")
        self.candidate = self.git("commit-tree", f"{self.head}^{{tree}}", "-p", self.base, "-p", self.head,
                                  "-m", "test combined candidate")
        self.assertEqual(len(self.cli("plan", repo=linked)["obligations"]), 2)
        self.assertEqual(self.cli("verify", repo=linked, code=1)["verdict"], "hold")

    def test_target_epoch_config_or_candidate_change_invalidates_green(self):
        extra = ("--require-guarantee", "lease")
        canonical = self.cli("plan", *extra)
        original = self.config.copy()
        receipt = self.receipt(canonical, "order", "tlc", guarantee="lease")
        for key, new_value in (("generation", 8), ("target", "other:main"), ("config_sha256", "c" * 64)):
            self.config = {**original, key: new_value}
            self.write_context()
            self.assertIn("stale", str(self.cli("verify", *extra, "--receipt", receipt, code=1)))
        self.config = original
        self.write_context()
        self.head = self.git("commit-tree", f"{self.head}^{{tree}}", "-p", self.base, "-m", "same tree, other head")
        self.candidate = self.head
        self.assertEqual(self.cli("plan", *extra)["subject"]["tree"], canonical["subject"]["tree"])
        self.assertIn("stale", str(self.cli("verify", *extra, "--receipt", receipt, code=1)))
        self.candidate = canonical["subject"]["candidate"]
        self.assertIn("candidate.parents", self.cli("plan", code=2))

    def test_stage_artifact_and_issuer_are_specific(self):
        extra = ("--require-guarantee", "save")
        self.assertIn("artifact_sha256", self.cli("plan", *extra, stage="rollout", code=2))
        self.config["artifact_sha256"] = "a" * 64
        self.write_context()
        plan = self.cli("plan", *extra, stage="rollout")
        r = self.receipt(plan, "readback", "acceptance")
        self.assertIn("wrong issuer", str(self.cli("verify", *extra, "--receipt", r, stage="rollout", code=1)))
        self.receipt(plan, "readback", "canary")
        self.assertEqual(self.cli("verify", *extra, "--receipt", r, stage="rollout")["verdict"], "pass")
        self.config["artifact_sha256"] = "b" * 64
        self.write_context()
        self.assertIn("stale", str(self.cli("verify", *extra, "--receipt", r, stage="rollout", code=1)))

    def test_malformed_sources_fail_closed(self):
        self.context.write_text('{"generation":1,"generation":1}')
        self.assertIn("duplicate", self.cli("plan", code=2))
        self.config["generation"] = True
        self.write_context()
        self.assertIn("generation", self.cli("plan", code=2))
        self.config["generation"] = 3
        self.write_context()
        self.base = "HEAD~1"
        self.assertIn("full lowercase", self.cli("plan", code=2))


    def test_policy_must_be_a_regular_tracked_file_with_nonempty_stage_checks(self):
        self.policy.unlink()
        self.policy.symlink_to("alternate.json")
        self.base = self.commit("symlink policy")
        self.doc.write_text("second branch")
        self.head = self.candidate = self.commit("valid subject")
        self.assertIn("regular tracked manifest", self.cli("plan", code=2))
        self.policy.unlink()
        self.policy.write_text(json.dumps({"version": 1, "guarantees": [{**BASE_RULE, "stages": {"merge": []}}]}))
        self.base = self.commit("malformed protected policy")
        self.doc.write_text("third branch")
        self.head = self.candidate = self.commit("another subject")
        self.assertIn("save.merge", self.cli("plan", code=2))
