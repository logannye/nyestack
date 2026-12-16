"""A controller uses the installed dispatch, signed review and gate commands in a real Git consumer."""

import hashlib
import json
from pathlib import Path
from runpy import run_path
import sqlite3
import subprocess
import sys
import time
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"


class BoundReviews(unittest.TestCase):
    def setUp(self):
        control = run_path(str(Path(__file__).with_name("test_verification_gate.py")))
        self.gate = gate = control["VerificationGateTests"]()
        gate.setUp()
        self.addCleanup(gate.doCleanups)
        gate.base = gate.head
        gate.source.write_text("print(20)\n")
        gate.candidate = gate.head = gate.commit("Change result")
        self.tree = gate.git("rev-parse", "HEAD^{tree}")
        self.key = gate.tmp / "reviewer"
        self.run_tool("ssh-keygen", "-q", "-t", "ed25519", "-f", self.key, "-N", "")
        public = self.key.with_suffix(".pub").read_text().split()[1]
        self.authority = gate.tmp / "authority"
        self.skills = ["gate-integration", "verify-journey"]
        self.names = [item for guide in self.skills for item in ("--skill", guide)]
        self.grants = {"version": 1, "reviewer": "observer", "key": public, "expires": int(time.time()) + 300,
                       "target": gate.config["target"], "generation": gate.config["generation"],
                       "claims": {s: {"claim_sha256": hashlib.sha256(s.encode()).hexdigest(),
                                      "output": "src/deep/tracked file.py"} for s in self.skills}}
        self.task = gate.tmp / "task"
        self.task.write_text("Read the result.")
        self.policy = gate.tmp / "policy"
        self.policy.write_text('{"version":1,"require_delivery":true,"rules":[]}')
        self.db = gate.tmp / "review.db"
        self.token = None
        self.plan_for("first")
        self.cmd("start", "--owner", "controller", "--policy", self.policy, "--task", self.task,
                 "--subject", self.tree, "--stage", "integration", "--require", "verify-journey", *self.bind)

    def plan_for(self, operation):
        self.authority.write_text(json.dumps(self.grants))
        self.gate.config["handoff"] = {"authority_sha256": hashlib.sha256(self.authority.read_bytes()).hexdigest(),
                                      "operation": operation}
        self.gate.write_context()
        self.plan = self.gate.cli("plan")
        self.bind = ["--authority", self.authority, "--gate-plan", self.plan["plan_sha256"]]
        self.receipts = [s for c, i in (("behavior", "public-driver"), ("readback", "acceptance"))
                         for s in ("--receipt", self.gate.receipt(self.plan, c, i))]

    def run_tool(self, *args, error=None):
        result = subprocess.run(args, cwd=self.gate.tmp, env=self.gate.env, capture_output=True, timeout=20)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn(b"Traceback", result.stderr)
            self.assertIn(error, result.stderr.decode())
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def cmd(self, action, *args, error=None):
        expect = ["--expect", self.token] if action not in ("start", "history", "status") else []
        data = self.run_tool(sys.executable, "-IB", SCRIPTS / "session.py", action, "--db", self.db,
                             *expect, *args, error=error)
        if action == "challenge" or error:
            return data
        row = json.loads(data)
        self.token = row["token"]
        return row

    def assign(self, worker, *extra):
        grant = self.cmd("assign", "--worker", worker, "--task", self.task, *self.names, *extra)
        receipt = self.gate.tmp / (worker + ".receipt")
        self.run_tool(sys.executable, "-IB", SCRIPTS / "skill_gate.py", "--policy", self.policy,
                      "dispatch", *grant["dispatch_args"], "--delivery-log", receipt,
                      "--result-repo", self.gate.repo, "--", sys.executable, "-IB", "-c",
                      "import sys; assert 'Required guide' in sys.stdin.read()")
        report = self.gate.tmp / (worker + ".report")
        self.assertEqual(self.gate.git("show", "HEAD:src/deep/tracked file.py"), "print(20)")
        report.write_text(f"Observed print(20) in the delivered blob for {grant['assignment']}.")
        return ["--assignment", grant["assignment"], "--delivery-log", receipt, "--result-tree", self.tree,
                "--result-repo", self.gate.repo, "--reviewer", "observer", "--verdict", "pass", "--evidence", report]

    def sign(self, args, name):
        data = self.cmd("challenge", *args)
        claim = json.loads(data)
        self.assertEqual(claim["plan_sha256"], self.plan["plan_sha256"])
        self.assertEqual(claim["outputs"]["verify-journey"]["artifact_sha256"], hashlib.sha256(b"print(20)\n").hexdigest())
        msg = self.gate.tmp / name
        msg.write_bytes(data)
        self.run_tool("ssh-keygen", "-Y", "sign", "-n", "nyestack-review-v1", "-f", self.key, msg)
        return ["--signature", msg.with_suffix(".sig")]

    def publish(self, code=0, token=None):
        return self.gate.cli("verify", *self.receipts, "--session", self.db, "--expect-session",
                             token or self.token, code=code)

    def effects(self):
        conn = sqlite3.connect(self.db)
        try:
            return [row for (body,) in conn.execute("SELECT body FROM events ORDER BY position")
                    if (row := json.loads(body))["kind"] == "publish"]
        finally:
            conn.close()

    def test_replacement_signed_output_and_publication_are_fenced(self):
        old = self.assign("first")
        stale_signature = self.sign(old, "old")
        self.assertIn("Complete assigned", self.publish(2))
        self.cmd("reopen", "--skill", self.skills[0], "--reason", "Replace the grant")
        fresh = self.assign("new")
        self.cmd("record", *old, *stale_signature, error="stale")
        self.cmd("record", *fresh, error="signature")
        self.cmd("record", *fresh, *stale_signature, error="signature mismatch")
        signature = self.sign(fresh, "new")
        self.cmd("record", *fresh[:-1], fresh[3], *signature, error="receipt")
        self.cmd("record", *fresh, *signature)
        self.cmd("record", *fresh, *signature, error="already used")
        self.assertEqual(self.gate.cli("verify", *self.receipts, code=1)["verdict"], "hold")
        self.assertEqual(self.effects(), [])
        old_token = self.token
        use = self.publish()["publication"]
        self.assertEqual(self.effects(), [use["entry"]])
        self.assertEqual(use["entry"]["assignments"], [fresh[1]])
        self.assertIn("stale session token", self.publish(2, old_token))
        self.assertEqual(self.cmd("status")["prior_uses"], ["first"])
        self.assertIn("already published", self.publish(2))
        self.assertEqual(len(self.effects()), 1)

    def test_changed_plan_needs_new_decision_and_real_output(self):
        args = self.assign("one")
        signature = self.sign(args, "first")
        self.cmd("record", *args, *signature)
        self.publish()
        self.cmd("status")
        self.grants["generation"] = self.gate.config["generation"] = 8
        self.plan_for("second")
        self.assertIn("current binding", self.publish(2))
        self.cmd("refresh", "--reason", "New assignment generation", *self.bind)
        fresh = self.assign("two")
        self.cmd("record", *fresh, *signature, error="mismatch")
        self.cmd("record", *fresh, *self.sign(fresh, "second"))
        raw = fresh[-1].read_bytes()
        fresh[-1].write_bytes(b"Changed after observation")
        self.assertIn("inputs changed", self.publish(2))
        fresh[-1].write_bytes(raw)
        self.publish()
        self.assertEqual([e["generation"] for e in self.effects()], [7, 8])
        self.cmd("status")
        self.grants["claims"][self.skills[0]]["output"] = "absent"
        self.plan_for("third")
        self.cmd("refresh", "--reason", "Different output", *self.bind)
        self.cmd("challenge", *self.assign("three"), error="regular tracked result")
        self.assertEqual(len(self.effects()), 2)

    def test_changed_adapter_holds_a_new_plan_even_after_all_local_receipts_pass(self):
        args = self.assign("typed")
        self.cmd("record", *args, *self.sign(args, "review"))
        original = self.plan
        gate = self.gate
        gate.base = gate.head
        gate.source.write_text("print(21)\n")
        gate.head = gate.candidate = gate.commit("Change only the adapter")
        self.plan_for("second")
        self.assertEqual(original["policy_sha256"], self.plan["policy_sha256"])
        self.assertEqual(original["obligations"], self.plan["obligations"])
        self.assertNotEqual(original["subject"]["tree"], self.plan["subject"]["tree"])
        self.assertIn("current binding", self.publish(2))
        self.assertFalse(self.effects())

    def test_revocation_and_publication_from_two_connections_cannot_both_use_the_token(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        args = self.assign("typed")
        self.cmd("record", *args, *self.sign(args, "review"))
        gate = self.gate
        barrier = Barrier(2)
        invoke = [sys.executable, "-IB"]
        writes = [
            [SCRIPTS / "session.py", "reopen", "--db", self.db, "--expect", self.token,
             "--skill", self.skills[0], "--reason", "replace reviewer"],
            [SCRIPTS / "verification_gate.py", "verify", "--repo", gate.repo, "--base", gate.base,
             "--head", gate.head, "--candidate", gate.candidate, "--context", gate.context, "--stage", "merge",
             "--session", self.db, "--expect-session", self.token, *self.receipts],
        ]

        def write(arguments):
            barrier.wait(10)
            return subprocess.run([*invoke, *arguments], cwd=gate.tmp, env=gate.env, capture_output=True, timeout=25)

        with ThreadPoolExecutor(max_workers=2) as pool:
            revoke, publish = pool.map(write, writes)
        self.assertCountEqual([revoke.returncode, publish.returncode], [0, 2], (revoke, publish))
        self.assertIn(b"stale session token", revoke.stderr + publish.stderr)
        self.assertEqual(len(self.effects()), int(publish.returncode == 0))
        self.assertEqual(self.cmd("history")["events"][-1]["kind"], "publish" if publish.returncode == 0 else "reopen")

    def test_expired_lease_cannot_publish_even_with_current_token(self):
        args = self.assign("short", "--ttl", "120")
        self.cmd("record", *args, *self.sign(args, "short"))
        expiry = self.cmd("history")["events"][1]["expires"]
        gate = self.gate
        # Freeze the clock at the first excluded second without a timing race or a production clock override.
        self.run_tool(sys.executable, "-IB", "-c",
                      f"import time,sys,runpy;time.time=lambda:{expiry};"
                      "sys.argv.pop(0);runpy.run_path(sys.argv[0],run_name='__main__')",
                      SCRIPTS / "verification_gate.py", "verify", "--repo", gate.repo, "--base", gate.base,
                      "--head", gate.head, "--candidate", gate.candidate, "--context", gate.context, "--stage", "merge",
                      "--session", self.db, "--expect-session", self.token, *self.receipts, error="inputs changed")
        self.assertEqual(self.effects(), [])
        self.cmd("reopen", "--skill", self.skills[0], "--reason", "Lease expired")
        grant = self.assign("replacement")
        self.cmd("record", *grant, *self.sign(grant, "replacement"))
        self.assertEqual(self.publish()["publication"]["entry"]["assignments"], [grant[1]])


if __name__ == "__main__":
    unittest.main()
