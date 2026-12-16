"""Independently exercise signed one-hop import, scoped use and revocation through the public CLIs."""

from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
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
HERE = SKILLS / "engineering-mode/scripts"
X = run_path(str(HERE / "exchange.py"))
EX = ROOT / "examples/verification/knowledge"


def write(path, data):
    path.write_bytes(X["S"]["encode"](data) + b"\n")
    return sha256(path.read_bytes()).hexdigest()


class Transfer(unittest.TestCase):
    def invoke(self, script, op, store, *args, fail=None):
        flags = ["--store", self.root / store]
        if op not in ("init", "find", "replay", "status", "history", "explain"):
            flags.extend(["--expect", self.status[store]["token"]])
        p = subprocess.run([sys.executable, "-IB", HERE / script, op, *flags, *args], cwd=self.root, timeout=25,
                           capture_output=True, text=True)
        if fail:
            self.assertEqual(p.returncode, 2, p.stdout)
            self.assertNotIn("Traceback", p.stderr)
            self.assertFalse(p.stdout)
            self.assertIn(fail, p.stderr)
            return
        self.assertEqual(p.returncode, 0, p.stderr)
        out = json.loads(p.stdout)
        if "token" in out:
            self.status.setdefault(store, {}).update(out)
        return out

    def initialize(self, store, action="init", public=None):
        policy = json.loads((EX / "policy.json").read_text())
        policy.update(project=store, reviewers={"steward": public or self.public})
        path = self.root / ("policy-" + store)
        return self.invoke("knowledge.py", action, store, "--policy", path, "--expect-policy", write(path, policy))

    def signer(self, name):
        secret = self.root / name
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "fixture", "-f", secret],
                       check=True, timeout=10)
        return secret.with_suffix(".pub").read_text().split()[1]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.status = {}
        self.public = self.signer("signer")
        for name in ("source", "receiver", "neighbor"):
            self.initialize(name)
        self.original = self.invoke("knowledge.py", "admit", "source", "--goal", "strict", "--route", "direct",
                                    "--task", "original", "--run", "first", "--file", f"witness={EX / 'witness.json'}")
        self.proposal = self.propose("receiver")
        self.permit = self.root / "permit"
        self.signature = self.root / "signature"
        self.terms = self.root / "terms"
        self.terms.write_bytes(b"approved test terms")

    def propose(self, name, **kw):
        row = self.status[name]
        return self.invoke("exchange.py", "propose", "source", "--recipient", name, "--receiver", row["authority"],
                           "--receiver-policy", row["policy"], "--evidence", self.original["evidence"],
                           "--issuer", "steward", "--consent-sha256", sha256(b"approved test terms").hexdigest(),
                           "--purpose", "refutation", "--target", "lab", "--classification", "public",
                           "--retention", "permanent-public-history", "--license", "CC0-1.0", "--attribution", "Public synthetic exercise", "--request", name,
                           "--expires", str(int(time.time()) + 1800), **kw)

    def signed(self, proposal, signer="signer"):
        expected = write(self.permit, proposal)
        signature = subprocess.run(["ssh-keygen", "-Y", "sign", "-f", self.root / signer, "-n",
                                    "nyestack-observation-v1"], input=self.permit.read_bytes(), timeout=10,
                                   capture_output=True, check=True)
        self.signature.write_bytes(signature.stdout)
        return ["--permit", self.permit, "--expect-permit", expected, "--signature", self.signature]

    def receive(self, dest, flags, **kw):
        return self.invoke("exchange.py", "receive", dest, *flags, "--source", self.root / "source",
                           "--task", "new-task", "--run", "reuse", **kw)

    def transfer(self, name):
        flags = self.signed(self.propose(name))
        offer = self.invoke("exchange.py", "offer", "source", *flags, "--terms", self.terms)
        result = self.receive(name, flags)
        self.assertEqual(offer["permission"], result["permission"])
        self.assertNotEqual(result["evidence"], self.original["evidence"])
        return result

    def use(self, name, ref, target="lab", purpose="refutation", **kw):
        path = self.root / "request"
        body = {"version": 1, "request": "use", "task": "independent", "goal": "strict",
                "claim": self.original["claim"], "purpose": purpose, "target": target, "stage": "review",
                "generation": 1, "plan_sha256": "b" * 64, "policy": self.status[name]["policy"]}
        return self.invoke("knowledge.py", "use", name, "--request", path, "--expect-request", write(path, body),
                           "--evidence", ref, **kw)

    def test_default_refusal_wrong_key_recipient_capacity_license_and_scope(self):
        flags = self.signed(self.proposal)
        self.receive("receiver", flags, fail="active source grant")
        self.receive("neighbor", flags, fail="match the enrolled project")
        self.signer("other")
        self.receive("receiver", self.signed(self.proposal, "other"), fail="signature verification failed")
        for key, value, reason in (("classification", "restricted", "sensitive"), ("license", "none", "license"),
                                   ("domain", "unrelated", "same claim"), ("expires", 1, "renew expired"),
                                   ("bytes", X["MAX_BYTES"] + 1, "capacity"), ("consent_sha256", "0"*64, "nonzero")):
            with self.subTest(field=key):
                self.receive("receiver", self.signed({**self.proposal, key: value}), fail=reason)
        self.assertFalse(list((self.root / "receiver/objects").iterdir()))
        self.assertEqual(self.invoke("knowledge.py", "status", "receiver")["evidence"], 0)

    def test_independent_replay_one_hop_scoped_use_revoke_both_replicas(self):
        one = self.transfer("receiver")
        two = self.transfer("neighbor")
        ref = one["evidence"]
        self.use("receiver", ref, target="another", fail="signed recipient")
        self.use("receiver", ref, purpose="report", fail="signed recipient")
        observed = self.invoke("knowledge.py", "replay", "receiver", "--evidence", ref)
        self.assertEqual(observed["observation"]["result"]["expected"], 0)
        self.assertEqual(observed["allowed_uses"], ["refutation"])
        accepted = self.use("receiver", ref)
        self.assertEqual(accepted["record"]["transfer"]["license"], "CC0-1.0")
        self.assertEqual(accepted["record"]["transfer"]["target"], "lab")
        self.invoke("exchange.py", "cancel", "source", "--permission", one["permission"], "--reason", "withdraw consent")
        self.assertEqual(self.invoke("knowledge.py", "find", "receiver")["matches"], [])
        self.invoke("knowledge.py", "explain", "receiver", "--evidence", ref, fail="active consent")
        held = self.invoke("knowledge.py", "history", "receiver")["decisions"]
        self.assertIn(ref, held[0]["open_support"])
        self.assertEqual(self.invoke("knowledge.py", "replay", "neighbor", "--evidence", two["evidence"])["status"],
                         "replayed")
        self.invoke("knowledge.py", "withdraw", "source", "--selector", "evidence:" + self.original["evidence"],
                    "--reason", "shared observation withdrawn")
        self.assertFalse(self.invoke("knowledge.py", "find", "neighbor")["matches"])
        self.use("neighbor", two["evidence"], fail="unavailable")
        self.assertFalse(self.invoke("knowledge.py", "find", "receiver")["matches"])

    def test_changed_terms_and_a_concurrent_revocation_cannot_clear_a_stale_use(self):
        import sqlite3
        from contextlib import closing

        one = self.transfer("receiver")
        ref = one["evidence"]
        other = self.root / "source/history.db"
        state = X["K"]["State"](X["K"]["Ledger"](self.root / "receiver"))
        req = {"version": 1, "request": "race", "task": "independent", "goal": "strict",
               "claim": self.original["claim"], "purpose": "refutation", "target": "lab", "stage": "review",
               "generation": 1, "plan_sha256": "b" * 64, "policy": self.status["receiver"]["policy"]}
        attempted = []

        def race():
            with closing(sqlite3.connect(other, timeout=0)) as db:
                with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                    db.execute("BEGIN EXCLUSIVE")
                attempted.append(True)

        state.use(req, ref, race)
        self.assertEqual(attempted, [True])
        self.terms.write_bytes(b"superseded")
        self.assertFalse(self.invoke("knowledge.py", "find", "receiver")["matches"])
        self.use("receiver", ref, fail="unavailable")

    def test_receiver_changed_key_does_not_revive_on_rollback_and_sender_loss_holds(self):
        one = self.transfer("receiver")
        two = self.transfer("neighbor")
        self.initialize("receiver", "configure", self.signer("new-key"))
        self.assertFalse(self.invoke("knowledge.py", "find", "receiver")["matches"])
        self.initialize("receiver", "configure")
        self.use("receiver", one["evidence"], fail="unavailable")
        (self.root / "source").rename(self.root / "offline")
        self.use("neighbor", two["evidence"], fail="unavailable")
        (self.root / "offline").rename(self.root / "source")
        self.initialize("source", "configure")
        self.assertFalse(self.invoke("knowledge.py", "find", "neighbor")["matches"])


if __name__ == "__main__":
    unittest.main()
