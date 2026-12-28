"""Protocol checks over real controller files, independent connections and isolated CLI worker processes."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from itertools import permutations
import json
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_frontier import SCRIPTS, frontier, store, work, key, submit, update, encode, Refusal, structural_tools

ENTRY = SCRIPTS / "frontier.py"


def race(*actions):
    barrier = threading.Barrier(len(actions), timeout=20)

    def execute(action):
        barrier.wait()
        try:
            return action()
        except Refusal:
            return "refused"

    with ThreadPoolExecutor(max_workers=len(actions)) as pool:
        return list(pool.map(execute, actions))


class ControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.release = frontier.installed()

    def setUp(self):
        structural_tools(self)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name).resolve() / "state"
        self.data = frontier.example(self.release)
        self.data["dispatch"]["lease_seconds"] = 9
        self.clock = 100
        control = patch.object(store, "time", SimpleNamespace(time=lambda: self.clock))
        control.start()
        self.addCleanup(control.stop)

    def start(self, **fields):
        self.data["dispatch"].update(fields)
        self.cut = submit(self.db, self.data)["cut"]

    def send(self, message, worker="w0"):
        return store.exchange(self.db, worker, message, self.release)

    def pull(self, i=0, worker="w0", action="pull"):
        return self.send(frontier.request(self.cut, key(i), self.release, action), worker)

    def inspect(self, **kwargs):
        return store.inspect(self.db, self.cut, **kwargs)

    def test_recover_lost_request_lost_reply_and_conflicting_retry(self):
        self.start(chunk=32)
        self.assertEqual(self.pull(action="lookup")["state"], "unknown")
        packet = self.pull()
        self.assertEqual(packet, self.pull())
        self.assertEqual(packet, self.pull(action="lookup"))
        self.assertEqual(set(packet["fragment"]), {"goal", "patterns", "signature", "fixed"})
        self.assertEqual(set(packet), {"schema", "ticket", "cut", "intent", "state", "fragment"})
        proposed = work.solve(packet)
        self.assertTrue(proposed["hits"])
        with self.assertRaises(Refusal):
            self.send(proposed, "w1")
        with self.assertRaises(Refusal):
            self.send(dict(proposed, ticket=key("wrong")))
        with self.assertRaises(Refusal):
            self.send(dict(proposed, hits=proposed["hits"] * 2))
        saved = self.send(proposed)
        self.clock += 10
        self.assertEqual(self.send(proposed), saved)
        self.assertEqual(self.pull(action="lookup"), saved)
        self.assertEqual(self.pull(), saved)
        with self.assertRaises(Refusal):
            self.send(dict(proposed, hits=[]))
        self.assertEqual(self.inspect()["charged"], 1)
        self.assertEqual(frontier.frontier_audit.reconcile(self.db, self.cut, self.release)["state"], "incomplete")
        self.assertEqual(store.history(self.db, self.cut)["attempts"][0]["receipt"], saved["receipt"])

    def test_credit_ledger_and_host_limits_survive_advance(self):
        self.start(capacity=2, per_host=1, credits=3)
        a = self.pull()
        self.assertEqual(self.pull(1, "w0")["state"], "busy")
        self.assertEqual(self.pull(1, "w1")["state"], "busy")
        b = self.pull(1, "w2")
        self.assertEqual(self.pull(2, "w3")["state"], "busy")
        after = update(self.data)
        after["dispatch"]["credits"] = 1
        with self.assertRaises(Refusal):
            submit(self.db, after, self.cut)
        after["dispatch"]["credits"] = 3
        old = self.cut
        self.cut = submit(self.db, after, old)["cut"]
        self.assertEqual(self.pull(3, "w3")["state"], "busy")
        for packet, name in [(a, "w0"), (b, "w2")]:
            with self.assertRaises(Refusal):
                self.send(work.solve(packet), name)
        self.clock += 9
        with self.assertRaises(Refusal):
            self.pull()
        self.assertEqual(self.pull(2)["state"], "assigned")
        self.assertEqual(self.pull(4, "w3")["state"], "exhausted")
        self.assertEqual(self.inspect()["remaining"], 0)
        self.assertFalse(store.history(self.db, old)["active"])
        self.assertEqual(len(store.history(self.db, old)["attempts"]), 2)

    def test_competing_clients_and_replies(self):
        self.start(capacity=2, per_host=1)
        result = race(*(lambda i=i: self.pull(i, f"w{i}") for i in range(4)))
        accepted = [(p, f"w{i}") for i, p in enumerate(result) if p["state"] == "assigned"]
        self.assertEqual([self.data["dispatch"]["workers"][w]["host"] for _, w in accepted], ["h0", "h1"])
        self.assertEqual(len({p["ticket"] for p, _ in accepted}), 2)
        self.assertEqual(self.inspect()["charged"], 2)
        packet, worker = accepted[0]
        answers = race(*(lambda: self.send(work.solve(packet), worker) for _ in range(4)))
        self.assertEqual(len({a["receipt"] for a in answers}), 1)
        self.assertEqual(self.inspect()["states"]["returned"], 1)
        other, name = accepted[1]
        self.send(work.solve(other), name)
        packets = race(*(lambda: self.pull(11) for _ in range(5)))
        self.assertEqual(len({p["ticket"] for p in packets}), 1)
        self.assertEqual(self.inspect()["charged"], 3)

    def test_conflicting_candidates_and_omissions(self):
        self.start(chunk=32)
        full = work.solve(self.pull())
        self.assertTrue(full["hits"])
        choices = race(lambda: self.send(full), lambda: self.send(dict(full, hits=[])))
        self.assertEqual(choices.count("refused"), 1)
        self.assertEqual(self.inspect(audit=True)["rows"][0]["audit"],
                         "missing-hits" if choices[0] == "refused" else "matched")
        for i in range(1, 3):
            result = work.solve(self.pull(i))
            self.send(dict(result, hits=[]))
        report = self.inspect(audit=True)
        self.assertEqual(report["states"]["returned"], 3)
        self.assertTrue(any(r["audit"] == "missing-hits" for r in report["rows"]))
        self.assertEqual(report["authority"], "none")
        result = frontier.frontier_audit.reconcile(self.db, self.cut, self.release)
        self.assertEqual(result["state"], "incomplete")
        self.assertEqual(result["first_gap"]["cause"], "missing-hits")
        with store.transaction(self.db, write=True) as db:
            db.execute("UPDATE attempts SET receipt='other' WHERE number=0")
        with self.assertRaises(Refusal):
            self.inspect()

    def test_revocation_during_check_and_competing_owners(self):
        self.start()
        packet = self.pull()
        checker = store.check_hits
        after = update(self.data)
        del after["dispatch"]["workers"]["w0"]

        def revoke(fragment, hits):
            submit(self.db, after, self.cut)
            return checker(fragment, hits)

        with patch.object(store, "check_hits", revoke), self.assertRaises(Refusal):
            self.send(work.solve(packet))
        with self.assertRaises(Refusal):
            self.pull(action="lookup")
        self.cut = key(after)
        with self.assertRaises(Refusal):
            self.pull(22)
        self.assertEqual(self.inspect()["states"], {"waiting": 8})
        next_a = update(after)
        next_b = deepcopy(next_a)
        next_b["dispatch"]["chunk"] = 5
        outcomes = race(lambda: submit(self.db, next_a, self.cut), lambda: submit(self.db, next_b, self.cut))
        self.assertEqual(outcomes.count("refused"), 1)
        self.assertEqual(next(item for item in outcomes if item != "refused")["charged"], 1)

    def test_lease_interleavings_against_single_slot_model(self):
        self.data["library"] = [self.data["library"][0]]
        for i, actions in enumerate(permutations(("expire", "finish", "retry"))):
            self.clock = 100
            self.db = self.db.with_name(f"model{i}")
            self.start(max_attempts=2)
            old = self.pull()
            recorded, expired, new = False, False, None
            for action in actions:
                if action == "expire":
                    self.clock += 9
                    expired = True
                if action == "retry":
                    attempt = self.pull(1, "w2")
                    state = "empty" if recorded else "assigned" if expired else "busy"
                    self.assertEqual(attempt["state"], state, actions)
                    if state == "assigned":
                        new = attempt
                if action == "finish":
                    if expired:
                        with self.assertRaises(Refusal):
                            self.send(work.solve(old))
                    else:
                        recorded = self.send(work.solve(old))["state"] == "recorded"
            self.assertEqual(self.pull(action="lookup")["state"], "recorded" if recorded else "expired")
            if new:
                self.assertNotEqual(new["ticket"], old["ticket"])
                self.send(work.solve(new), "w2")
            self.assertEqual(self.inspect()["charged"], 1 + int(new is not None))
            self.assertEqual(self.inspect()["states"], {"returned": 1} if recorded or new else {"expired": 1})

    def test_expired_last_attempt_and_clock_regression(self):
        self.data["library"] = [self.data["library"][0]]
        self.start(max_attempts=1)
        self.pull()
        self.clock = 99
        with self.assertRaises(Refusal):
            self.pull()
        self.clock += 10
        self.assertEqual(self.pull(1)["state"], "incomplete")
        self.assertEqual(self.inspect()["states"], {"expired": 1})

    def test_admission_and_stale_pagination(self):
        self.start()
        msg = frontier.request(self.cut, key(0), self.release)
        rev = self.inspect()["revision"]
        for edit in (dict(worker="w1"), dict(clock=100), dict(action="commit"), dict(provider=key("other")),
                     dict(db="foreign"), dict(cut=key("unknown")), dict(schema=1)):
            with self.assertRaises(Refusal):
                self.send(dict(msg, **edit))
        with self.assertRaises(Refusal):
            self.pull(0, "unapproved")
        self.assertEqual(self.inspect()["charged"], 0)
        self.pull()
        with self.assertRaises(Refusal):
            self.inspect(revision=rev)

    def test_balance_after_reassignment_and_clock_boundary(self):
        self.data["library"] = [self.data["library"][0]]
        self.start(capacity=1)
        stale = self.pull()
        self.assertEqual(self.inspect()["reserved"], 1)
        self.clock += 9
        current = self.pull(1, "w2")
        self.assertEqual(self.inspect()["reserved"], 1)
        with self.assertRaises(Refusal):
            self.send(work.solve(stale))
        self.send(work.solve(current), "w2")
        self.assertEqual(self.inspect()["reserved"], 0)
        with store.transaction(self.db) as db:
            self.assertEqual(db.execute("SELECT sum(n) FROM usage").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT count(*) FROM reservations").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT count(*) FROM attempts").fetchone()[0], 2)

    def test_distinct_first_writers(self):
        conflicting = deepcopy(self.data)
        conflicting["dispatch"]["capacity"] = 1
        result = race(lambda: submit(self.db, self.data), lambda: submit(self.db, conflicting))
        self.assertEqual(result.count("refused"), 1)
        winner = next(r for r in result if r != "refused")
        self.assertIn(winner["cut"], (key(self.data), key(conflicting)))
        with store.transaction(self.db) as db:
            self.assertEqual(store.summary(db), winner)

    def test_reconstruct_inventory_from_approved_bytes(self):
        self.start(chunk=32)
        for i in range(3):
            self.send(work.solve(self.pull(i)))
        audit = frontier.frontier_audit.reconcile
        good = audit(self.db, self.cut, self.release)
        self.assertEqual((good["state"], good["hits"], good["authority"]), ("reproduced", 4, "none"))
        for sql, field in (
            ("UPDATE usage SET n=1 WHERE level='scope'", "usage"),
            ("UPDATE attempts SET recorded=expires WHERE number=0", "jobs[0].attempts"),
            ("UPDATE attempts SET receipt='unknown' WHERE number=1", "receipt"),
            ("DELETE FROM suppliers", "suppliers"),
            ("UPDATE pages SET body=X'7B7D'", "jobs[0]"),
            ("DELETE FROM jobs WHERE number=2", "jobs.count"),
        ):
            alternative = self.db.with_name("altered")
            alternative.write_bytes(self.db.read_bytes())
            alternative.chmod(0o600)
            with store.transaction(alternative, write=True) as db:
                db.execute(sql)
            with self.subTest(sql=sql), self.assertRaises(Refusal) as held:
                audit(alternative, self.cut, self.release)
            self.assertEqual(held.exception.field, field)
        self.assertEqual(audit(self.db, self.cut, self.release), good)

    def test_new_cut_interrupts_reconstruction(self):
        self.start()
        audit = frontier.frontier_audit
        copy = audit.batch

        def advance_after_copy(*args):
            result = copy(*args)
            submit(self.db, update(self.data), self.cut)
            return result

        with patch.object(audit, "batch", advance_after_copy), self.assertRaises(Refusal) as held:
            audit.reconcile(self.db, self.cut, self.release)
        self.assertEqual(held.exception.field, "revision")

    def test_many_logical_leases_and_reverse_delivery(self):
        n = 96
        workers = {f"slot{i}": dict(host=f"host{i // 8}", slots=1) for i in range(4096)}
        pattern = self.data["library"][0]
        self.data["library"] = [dict(pattern, version=key(["law", i])) for i in range(n + 1)]
        self.start(workers=workers, per_host=8, capacity=n, credits=n + 1)
        pending = [self.pull(i, f"slot{i}") for i in range(n)]
        self.assertEqual(len({p["ticket"] for p in pending}), n)
        self.assertEqual(self.pull(n, "slot4095")["state"], "busy")
        for i in reversed(range(n)):
            self.send(work.solve(pending[i]), f"slot{i}")
        last = self.pull(n, "slot4095")
        self.send(work.solve(last), "slot4095")
        self.assertEqual(self.inspect()["states"], {"returned": n + 1})
        found, offset = set(), 0
        while offset is not None:
            section = self.inspect(start=offset, audit=True)
            self.assertTrue(all(r["audit"] == "matched" for r in section["rows"]))
            found.update(section["sources"])
            offset = section["next"]
        self.assertEqual(found, {s["version"] for s in self.data["library"]})
        verified = frontier.frontier_audit.reconcile(self.db, self.cut, self.release)
        self.assertEqual((verified["state"], verified["hits"]), ("reproduced", n + 1))


class ProcessTests(unittest.TestCase):
    def setUp(self):
        structural_tools(self)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name).resolve()
        self.db = self.directory / "log.db"
        self.source = self.run_cli("example")
        self.file = self.directory / "manifest"
        self.file.write_bytes(encode(self.source))
        self.cut = key(self.source)
        status = self.run_cli("load", "--db", self.db, "--input", self.file, "--pin", self.cut)
        self.assertEqual(status["jobs"], 8)

    def run_cli(self, *args, data=b"", code=0):
        proc = subprocess.run([sys.executable, "-IB", ENTRY, *args], input=data, cwd=self.directory,
                              capture_output=True, timeout=45)
        self.assertEqual(proc.returncode, code, proc.stderr)
        if code:
            self.assertIn(b"NYE-FRONTIER-01", proc.stderr)
            self.assertFalse(proc.stdout)
            return proc.stderr
        return json.loads(proc.stdout)

    def test_three_real_process_pairs_and_restart(self):
        # Each worker uses only its private directory and a framed duplex channel to an owner-bound relay.
        pairs = []
        with ExitStack() as stack:
            for i in range(3):
                name = f"w{i}"
                root = self.directory / name
                root.mkdir(mode=0o700)
                a, b = socket.socketpair()
                with a, b:
                    owner = stack.enter_context(subprocess.Popen(
                        [sys.executable, "-IB", ENTRY, "relay", "--worker", name, "--db", self.db],
                        stdin=a, stdout=a, stderr=subprocess.PIPE, cwd=self.directory))
                    worker = stack.enter_context(subprocess.Popen(
                        [sys.executable, "-IB", ENTRY, "worker", "--worker", name, "--cut", self.cut,
                         "--intent", key(i), "--count", "2"], stdin=b, stdout=b, stderr=subprocess.PIPE, cwd=root,
                        env={"HOME": str(root), "TMPDIR": str(root), "PATH": "/bin:/usr/bin"}))
                pairs.append((owner, worker, root))
            try:
                receipts = set()
                for owner, worker, root in pairs:
                    report = worker.communicate(timeout=45)[1]
                    err = owner.communicate(timeout=45)[1]
                    self.assertEqual(worker.returncode, 0, (report, err))
                    self.assertEqual(owner.returncode, 0, err)
                    for line in report.splitlines():
                        receipts.add(json.loads(line)["receipt"])
                    self.assertEqual(list(root.iterdir()), [])
            finally:
                for owner, worker, _ in pairs:
                    for p in (owner, worker):
                        if p.poll() is None:
                            p.kill()
        self.assertEqual(len(receipts), 6)
        status = self.run_cli("status", "--db", self.db)
        self.assertEqual(status["charged"], 6)
        args = ["--db", self.db, "--cut", self.cut]
        self.assertEqual(self.run_cli("view", *args), self.source["view"])
        incomplete = subprocess.run([sys.executable, "-IB", ENTRY, "reconcile", *args], capture_output=True,
                                    cwd=self.directory, timeout=45)
        self.assertEqual(incomplete.returncode, 3)
        self.assertEqual(json.loads(incomplete.stdout)["state"], "incomplete")
        report = self.run_cli("inspect", *args, "--audit")
        self.assertEqual(report["states"], {"waiting": 2, "returned": 6})
        self.assertEqual({r["receipt"] for r in report["rows"] if r["audit"] == "matched"}, receipts)
        first = self.run_cli("history", *args, "--limit", "1")
        second = self.run_cli("history", *args, "--start", str(first["next"]))
        self.assertEqual({p["receipt"] for p in first["attempts"] + second["attempts"]}, receipts)
        with sqlite3.connect(self.db.as_uri() + "?mode=ro", uri=True) as db:
            self.assertEqual(db.execute("pragma integrity_check").fetchall(), [("ok",)])
            self.assertEqual(db.execute("select count(distinct ticket),count(distinct receipt) from attempts")
                             .fetchone(), (6, 6))
        db.close()

    def test_mismatch_location_and_native_parent(self):
        status = self.run_cli("inspect", "--db", self.db, "--cut", self.cut)
        target = next(g for g, node in status["plan"]["groups"].items() if node["goal"] == [4, [0], [0]])
        cmd = ["explain", "--db", self.db, "--cut", self.cut, "--target", target, "--supplier"]
        missed = self.run_cli(*cmd, key("near"))
        self.assertEqual((missed["conflict"], missed["path"]), ("constant", [1]))
        aligned = self.run_cli(*cmd, key("general"))
        self.assertEqual(aligned["renames"], [[5, 4]])
        self.assertEqual(aligned["arguments"], [[0, [0]]])
        self.assertEqual(aligned["authority"], "none")
        self.assertTrue(aligned["premises"])
        next_data = update(self.source)
        next_data["view"]["current"]["evidence"][0]["body"]["state"] = "withdrawn"
        submit(self.db, next_data, self.cut)
        self.run_cli(*cmd, key("general"), code=2)
        actual = self.run_cli("view", "--db", self.db, "--cut", key(next_data), "--with-parent")
        self.assertEqual(actual, dict(next_data["view"], previous=self.source["view"]["current"]))
        native, wake, _ = frontier.method_work.prepare(actual)
        obs = self.run_cli("inspect", "--db", self.db, "--cut", key(next_data))
        self.assertEqual((obs["plan"]["projection"], obs["wake"]), (native, wake))

    def test_crash_before_commit_and_lost_response(self):
        # Exit inside the actual pull transaction, then after it committed but before emitting a response.
        program = """
import sys, os
sys.path.insert(0,sys.argv[1])
import frontier as f
args=f.parser().parse_args(['request','--cut',sys.argv[3],'--intent',sys.argv[4]])
message=f.command(args)
if sys.argv[5]=='before':
    with f.store.transaction(sys.argv[2],write=True) as db:
        f.store.pull(db,'w0',message,message['provider'])
        os._exit(24)
f.store.exchange(sys.argv[2],'w0',message,message['provider'])
os._exit(25)
"""
        intent = key("crash")
        for stage, rc, expected in (("before", 24, 0), ("after", 25, 1)):
            outcome = subprocess.run([sys.executable, "-IB", "-c", program, SCRIPTS, self.db, self.cut, intent,
                                      stage], cwd=self.directory, capture_output=True, timeout=45)
            self.assertEqual(outcome.returncode, rc, outcome.stderr)
            self.assertEqual(self.run_cli("status", "--db", self.db)["charged"], expected)
        req = self.run_cli("request", "--cut", self.cut, "--intent", intent, "--lookup")
        relay = ["relay", "--db", self.db, "--worker", "w0"]
        packet = self.run_cli(*relay, data=encode(req) + b"\n")
        proposal = self.run_cli("solve", data=encode(packet) + b"\n")
        receipt = self.run_cli(*relay, data=encode(proposal) + b"\n")
        self.assertEqual(self.run_cli(*relay, data=encode(req) + b"\n"), receipt)
        self.assertEqual(receipt["authority"], "none")

    def test_refuse_malformed_frames_and_secret_diagnostics(self):
        relay = ["relay", "--db", self.db, "--worker", "w0"]
        for bad in (b'{}\n', b'{"schema":"private","schema":"x"}\n', b"[]\n", b"null\n", b"{}",
                    b"x" * (2**20) + b"\n", b'{"cut":1.5}\n'):
            error = self.run_cli(*relay, data=bad, code=2)
            for hidden in (b"private", b"manifest", b"log.db", self.cut.encode()):
                self.assertNotIn(hidden, error)
        self.assertEqual(self.run_cli("status", "--db", self.db)["charged"], 0)
        self.run_cli("load", "--db", self.db, "--input", self.file, "--pin", key("wrong"), code=2)


if __name__ == "__main__":
    unittest.main()
