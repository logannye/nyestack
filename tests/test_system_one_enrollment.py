"""Run the real gate against a disposable consumer. Observer reports here are test fixtures."""

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
EXAMPLE = SKILLS / "build-with-system-one"
GATE = SKILLS / "engineering-mode/scripts/verification_gate.py"
KINDS = {"guard": "proof", "delivery": "bounded", "correspondence": "refinement", "consumer": "test"}


class TicketEnrollmentTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.tmp = Path(scratch.name)
        self.repo = self.tmp / "repo"
        self.env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        shutil.copytree(EXAMPLE / "examples/enrollment", self.repo / ".nyestack")
        self.git("init", "-q")
        self.base = self.commit("enroll assignment")
        shutil.copytree(EXAMPLE / "formal", self.repo / "formal")
        (self.repo / "src/tickets").mkdir(parents=True)
        shutil.copyfile(EXAMPLE / "scripts/policy.py", self.repo / "src/tickets/policy.py")
        self.candidate = self.commit("add recipient and its formal model")
        self.context = self.tmp / "context.json"
        self.configure(1)

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=fixture", "-c", "user.email=test@localhost",
                                        *args], cwd=self.repo, env=self.env, text=True).strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def configure(self, generation):
        self.context.write_text(json.dumps({"target": "example/tickets:main", "generation": generation,
                                            "config_sha256": sha256(b"fixture configuration").hexdigest()}))

    def cli(self, mode, *args, code=0):
        result = subprocess.run([sys.executable, "-IB", GATE, mode, "--repo", self.repo, "--stage", "merge",
                                 "--context", self.context, "--base", self.base, "--head", self.candidate,
                                 "--candidate", self.candidate, *args], env=self.env, text=True, cwd=self.tmp,
                                capture_output=True, timeout=15)
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        if code == 2:
            return result.stderr
        data = json.loads(result.stdout)
        if mode == "verify":
            self.assertEqual(data["verdict"], {0: "pass", 1: "hold"}[code])
        return data

    def issue(self, plan, **guard_edits):
        """Simulate independent observation messages to isolate the gate's binding checks."""
        checks = plan["composition"]["contracts"]["ticket-assignment"]["stages"]["merge"]["checks"]
        self.assertEqual({key: row["rule"]["kind"] for key, row in checks.items()}, KINDS)
        args = []
        for item in plan["obligations"]:
            name = item["check"]
            identity = {**item, "plan_sha256": plan["plan_sha256"]}
            facts = {"report_sha256": sha256(f"fixture {name}".encode()).hexdigest()}
            if name == "guard":
                source = (self.repo / "formal/Policy.lean").read_bytes()
                facts.update({"theorem": "SystemOne.eligible_exact", "statement_sha256": sha256(source).hexdigest(),
                              "axioms": ["propext", "Quot.sound"], "toolchain": "leanprover/lean4:v4.29.1",
                              **guard_edits})
            evidence = {**identity, "kind": KINDS[name], "scope": checks[name]["scope"], "facts": facts}
            raw = json.dumps(evidence).encode()
            receipt = {**identity, "status": "pass", "version": 1, "evidence_sha256": sha256(raw).hexdigest()}
            (self.tmp / name).write_bytes(raw)
            (self.tmp / (name + ".receipt")).write_text(json.dumps(receipt))
            args.extend(["--receipt", name + ".receipt", "--evidence", name])
        return args

    def test_typed_observations_and_negative_controls(self):
        plan = self.cli("plan")
        self.assertTrue({"build-with-system-one", "verify-contracts", "verify-protocol", "check-refinement"}
                        <= set(plan["skills"]))
        self.assertEqual(len(plan["obligations"]), 4)
        self.assertEqual({row["check"] for row in plan["obligations"]}, set(KINDS))
        args = self.issue(plan)
        self.assertEqual(self.cli("verify", *args)["plan_sha256"], plan["plan_sha256"])
        for name in KINDS:
            with self.subTest(missing=name):
                pos = args.index(name)
                partial = args[:pos - 1] + args[pos + 1:]
                self.assertIn(f"{name}: missing evidence", str(self.cli("verify", *partial, code=1)))
        guard = self.tmp / "guard"
        forged = json.loads(guard.read_bytes())
        forged["facts"]["report_sha256"] = "0" * 64
        guard.write_text(json.dumps(forged))
        self.assertIn("evidence bytes", self.cli("verify", *args, code=2))
        for edits in ({"theorem": "SystemOne.other"}, {"statement_sha256": "0" * 64}, {"axioms": ["sorryAx"]}):
            with self.subTest(edits=edits):
                self.assertIn("recheck the exact theorem", str(self.cli("verify", *self.issue(plan, **edits), code=1)))
        args = self.issue(plan)
        self.configure(2)
        self.assertIn("stale", str(self.cli("verify", *args, code=1)))

    def test_new_writer_outside_enrolled_ticket_paths(self):
        self.base = self.candidate
        (self.repo / "src/repair.py").write_text("# An unclassified writer\n")
        self.candidate = self.commit("unregistered repair")
        self.assertIn("NYE-CONTRACT-001", self.cli("plan", code=2))


if __name__ == "__main__":
    unittest.main()
