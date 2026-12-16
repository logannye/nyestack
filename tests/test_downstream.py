"""Exercise the actual private registry from an unrelated consuming Git project, including installed layouts."""

import base64
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
if __name__ == "__main__" and sys.argv[1:2] == ["--skills"]:
    SKILLS = Path(sys.argv[2]).resolve()
    del sys.argv[1:3]
SCRIPTS = SKILLS / "engineering-mode/scripts"
EX = ROOT / "examples/verification/knowledge"
O = run_path(str(SCRIPTS / "outputs.py"))
E = run_path(str(SCRIPTS / "project_events.py"))


def write(path, data):
    path.write_bytes(json.dumps(data).encode())
    return sha256(path.read_bytes()).hexdigest()


class Consumer(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        self.repo = self.root / "client"
        self.repo.mkdir()
        self.store = self.root / "authority"
        self.file = self.repo / "claim.json"
        self.git("init", "-q")
        self.invoke("adopt.py", "apply", "--root", self.repo)
        base = self.commit()
        self.file.write_bytes((EX / "witness.json").read_bytes())
        candidate = self.commit()
        policy = EX / "policy.json"
        response = self.invoke("knowledge.py", "init", "--store", self.store, "--policy", policy,
                               "--expect-policy", sha256(policy.read_bytes()).hexdigest())
        self.tip = response["token"]
        entry = self.admit("first", self.file)
        name = "verify-contracts"
        info = self.invoke("outputs.py", "describe", name)
        self.binding = {"version": 1, "skill": name, "closure_sha256": info["closure_sha256"],
                        "output": info["output"], "goal": entry["goal"], "claim": entry["claim"],
                        "method": "strict-boundary", "purpose": "refutation"}
        self.selection = {self.file.name: entry["evidence"]}
        self.plan = {"version": 1, "destination": "internal", "priority": "ordinary", "mode": "enforced",
                     "project": response["project"], "policy": response["policy"], "generation": 1,
                     "base": base, "candidate": candidate, "outputs": {self.file.name: self.binding}}

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
                                        "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
                                        *args], cwd=self.repo, text=True, timeout=10).strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "test")
        return self.git("rev-parse", "HEAD")

    def invoke(self, name, *args, code=0, fail=None):
        done = subprocess.run([sys.executable, "-IB", SCRIPTS / name, *args], cwd=self.root,
                              capture_output=True, timeout=30, text=True)
        self.assertEqual(done.returncode, 2 if fail else code, str(args) + (done.stderr or done.stdout[:1200]))
        if fail:
            self.assertIn(fail, done.stderr)
            self.assertNotIn("Traceback", done.stderr)
            self.assertFalse(done.stdout)
            return
        return json.loads(done.stdout) if done.stdout.startswith("{") else done.stdout

    def admit(self, name, path):
        result = self.invoke("knowledge.py", "admit", "--expect", self.tip, "--store", self.store,
                             "--goal", "strict", "--route", "direct", "--run", name, "--task", "builder",
                             "--file", f"witness={path}")
        self.tip = result["token"]
        return result

    def project(self, op, *args, **kwargs):
        flags = ["--store", self.store]
        if op != "status":
            flags.extend(["--expect", self.tip])
        if op not in ("status", "retire"):
            plan = self.root / "plan"
            flags.extend(["--plan", plan, "--expect-plan", write(plan, self.plan), "--root", self.repo])
        if op in ("check", "publish"):
            selection = self.root / "selection"
            flags.extend(["--selection", selection, "--expect-selection", write(selection, self.selection)])
        if op in ("assign", "publish", "read", "retire"):
            flags.extend(["--active", self.active])
        result = self.invoke("adopt.py", "project", op, *flags, *args, **kwargs)
        if result:
            self.tip = result["token"]
            if op == "activate":
                self.active = result["active"]
        return result

    def assign(self, name, **kw):
        grant = ["--worker", name, "--attempt", name]
        result = self.project("assign", *grant, "--expires", str(int(time.time()) + 300), **kw)
        if result:
            return [*grant, "--lease", result["lease"], "--operation", "first"]

    def rows(self):
        with closing(sqlite3.connect(self.store / "history.db")) as db:
            return [json.loads(row[0])["record"] for row in db.execute("SELECT body FROM events ORDER BY position")
                    if json.loads(row[0])["type"] == "project"]

    def test_explicit_modes_wrong_neighbor_then_real_readback_and_restore(self):
        self.plan["mode"] = "advisory"
        tip = self.tip
        self.assertFalse(self.project("preview")["activated"])
        self.project("activate", fail="approve an enforced plan")
        self.project("check", fail="select shadow")
        self.plan["mode"] = "shadow"
        self.assertEqual(self.project("check")["authority"], "replay only")
        self.assertEqual(self.tip, tip)
        self.assertFalse(self.rows())
        self.plan["mode"] = "enforced"
        self.file.write_bytes(b'{"free":7,"requested":6}')
        self.plan["candidate"] = self.commit()
        self.project("activate")
        worker = self.assign("early")
        self.project("publish", *worker, fail="exact bytes")
        self.assertFalse([r for r in self.rows() if r["action"] == "publish"])
        self.file.write_bytes(b'{"requested":7,"free":7}')
        self.plan["candidate"] = self.commit()
        self.plan["generation"] = 2
        self.project("activate")
        # A delayed proof remains useful. The original writer has no authority to publish it.
        self.selection[self.file.name] = self.admit("second", self.file)["evidence"]
        self.project("publish", *worker, fail="replaced or expired")
        replacement = self.assign("fresh")
        self.project("publish", *replacement)
        original = self.rows()
        self.assertEqual(original[-1]["artifacts"], {self.file.name: sha256(self.file.read_bytes()).hexdigest()})
        self.assertEqual(self.project("status")["operations"], ["first"])
        self.project("publish", *replacement, fail="already published")
        self.assertEqual(original, self.rows())
        values = self.project("read", "--operation", "first")
        self.assertEqual(base64.b64decode(values["data_base64"][self.file.name]), self.file.read_bytes())
        snapshot = self.root / "frozen"
        saved = self.invoke("knowledge.py", "backup", "--store", self.store, "--directory", snapshot, "--expect", self.tip)
        self.store = self.root / "restored"
        self.invoke("knowledge.py", "restore", "--store", self.store, "--snapshot", snapshot, "--expect-tip", self.tip,
                    "--expect-manifest", saved["manifest_sha256"])
        self.assertEqual(original, self.rows())
        self.assertEqual(values, self.project("read", "--operation", "first"))
        result = self.invoke("knowledge.py", "withdraw", "--store", self.store, "--expect", self.tip,
                             "--selector", "evidence:" + self.selection[self.file.name], "--reason", "invalid scope")
        self.assertEqual(result["publications"], {"first": "internal"})
        self.project("read", "--operation", "first", fail="stale")
        self.tip = result["token"]
        self.project("read", "--operation", "first", fail="current evidence")
        self.invoke("knowledge.py", "restore", "--store", self.root / "stale", "--snapshot", snapshot,
                    "--expect-tip", self.tip, "--expect-manifest", saved["manifest_sha256"], fail="withdrawals")

    def test_revoked_replaced_and_retired_attempts_cannot_publish(self):
        self.project("activate")
        old = self.assign("old")
        new = self.assign("replacement")
        self.project("publish", *old, fail="replaced or expired")
        self.assign("old", fail="never recycle")
        self.project("retire", "--destination", "internal", "--reason", "new policy")
        self.project("publish", *new, fail="active enforced")
        self.project("activate", fail="strictly newer")
        self.plan["generation"] = 2
        self.project("activate")
        lease = self.assign("latest")
        policy = EX / "policy.json"
        result = self.invoke("knowledge.py", "configure", "--store", self.store, "--expect", self.tip,
                             "--policy", policy, "--expect-policy", sha256(policy.read_bytes()).hexdigest())
        self.tip = result["token"]
        self.project("publish", *lease, fail="active enforced")
        self.assertFalse(self.project("status")["operations"])

    def test_paths_new_writers_missing_inputs_and_older_readers(self):
        self.project("activate")
        worker = self.assign("active")
        for name, raw in (("paper.md", b"sample"), ("plot.jpg", b"fixture"), ("audit.ipynb", b"{}"),
                          ("writer.py", b"import pathlib\ndef main(path):\n    path.write_text('new')\n")):
            (self.repo / name).write_bytes(raw)
        head = self.commit()
        self.project("publish", *worker, fail="HEAD differs")
        self.plan["candidate"] = head
        info = self.project("preview", code=1)["inventory"]
        self.assertEqual(info["unknown"], ["audit.ipynb", "paper.md", "plot.jpg", "writer.py"])
        self.assertEqual(info["paths"]["writer.py"]["signals"],
                         ["entry point", "import pathlib", "interface main", "possible writer write_text at line 3"])
        self.project("publish", *worker, fail="unsupported path")
        self.file.unlink()
        self.plan["candidate"] = self.commit()
        self.assertEqual(self.project("preview", code=1)["inventory"]["missing"], ["claim.json"])
        self.plan["version"] = 2
        self.project("activate", fail="version 1")
        self.assertEqual(len(self.rows()), 2)

    def test_partial_layout_custom_contract_and_missing_runtime_hold(self):
        self.binding["closure_sha256"] = "b" * 64
        self.project("activate", fail="dependencies")
        root = self.root / "partial"
        shutil.copytree(SKILLS / "engineering-mode", root / "engineering-mode")
        info = O["inventory"](root)
        self.assertIn("verify-contracts", info["missing"])
        self.assertTrue(O["describe"]("verify-contracts", root)["missing"])
        self.plan["outputs"][self.file.name] = {
            **self.binding, "method": "lean", "purpose": "premise", "goal": "single",
            "closure_sha256": O["describe"]("verify-contracts")["closure_sha256"],
            "claim": O["C"]["claim_id"](json.loads((EX / "policy.json").read_bytes())["goals"]["single"]["claim"])}
        self.assertIn("--lean", self.project("preview", code=1)["requirements"]["claim.json"]["missing"])
        self.project("activate", fail="--lean")

    def test_defer_ordinary_work_keep_urgent_capacity_and_expire_leases(self):
        slots, attempts = {}, set()
        t = 100
        def reserve(n, priority="ordinary"):
            name = f"slot-{n}"
            common = {"destination": name, "policy": self.plan["policy"], "time": t, "version": 1}
            plan = {**self.plan, "destination": name, "priority": priority}
            E["transition"](slots, attempts, {}, name, {**common, "action": "activate", "plan": plan},
                            self.plan["policy"], {})
            E["transition"](slots, attempts, {}, "lease", {**common, "active": name, "worker": name,
                             "attempt": name, "action": "assign", "expires": t+1}, self.plan["policy"], {})
        for i in range(6):
            reserve(i)
        with self.assertRaisesRegex(ValueError, "deferred"):
            reserve(6)
        reserve(7, "urgent")
        reserve(8, "urgent")
        self.assertEqual(E["capacity"](slots, t)["urgent"], 0)
        with self.assertRaisesRegex(ValueError, "deferred"):
            reserve(9, "urgent")
        self.assertEqual(E["capacity"](slots, t + 1)["ordinary"], 6)
        with self.assertRaisesRegex(ValueError, "replaced or expired"):
            E["transition"](slots, attempts, {}, "publish", {"action": "publish", "version": 1,
                            "destination": "slot-0", "policy": self.plan["policy"], "time": t+1,
                            "worker": "slot-0", "attempt": "slot-0", "active": "slot-0", "lease": "lease",
                            "selection": {}, "artifacts": {}, "operation": "operation", "support": []},
                            self.plan["policy"], {})


if __name__ == "__main__":
    unittest.main()
