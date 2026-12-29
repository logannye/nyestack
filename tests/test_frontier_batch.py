"""Local pinned batches. Check the owner log, lost replies, worker scope and a finite recovery model."""

import hashlib
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_frontier import SCRIPTS, Refusal, encode, frontier, key, store, structural_tools, submit, update, work
import frontier_batch as batch


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


class BatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.provider = frontier.installed()

    def setUp(self):
        structural_tools(self)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.db = self.root / "owner"
        self.data = frontier.example(self.provider)
        self.cut = key(self.data)

    def plan(self, **changes):
        body = dict(schema="nyestack.frontier-batch/1", cut=self.cut, intent=key("run"), provider=self.provider,
                    authority="none", count=1, workers=["w0"])
        return {**body, **changes}

    def cli(self, *options, code=0, tool="frontier_batch.py"):
        child = subprocess.run([sys.executable, "-IB", SCRIPTS / tool, *options], capture_output=True,
                               timeout=60, cwd=self.root)
        self.assertEqual(child.returncode, code, child.stderr)
        if code == 2:
            self.assertEqual(child.stdout, b"")
            return child.stderr
        self.assertEqual(child.stderr, b"")
        return child.stdout

    def execute(self, body, path=None):
        return batch.run(path or self.db, encode(body), digest(body), self.provider)

    def test_serial_and_concurrent_cli_and_receipt_readback(self):
        results = []
        for workers in (["w0"], ["w0", "w1"]):
            db = self.root / str(len(workers))
            submit(db, self.data)
            opts = [arg for name in workers for arg in ("--worker", name)]
            raw = self.cli("plan", "--cut", self.cut, "--count", "8", "--intent", key("run"), *opts)
            expected = self.plan(count=8, workers=workers)
            self.assertEqual(json.loads(raw), expected)
            path = self.root / "plan"
            path.write_bytes(raw)
            args = ("run", "--db", db, "--input", path, "--pin", hashlib.sha256(raw).hexdigest())
            output = self.cli(*args)
            self.assertEqual(self.cli(*args), output)
            summary = json.loads(output)
            self.assertEqual(summary["batch"], args[-1])
            self.assertEqual(summary["state"], "reproduced")
            self.assertEqual(summary["authority"], "none")
            self.assertEqual([summary[k] for k in ("jobs", "returned", "recorded", "cumulative_charges", "hits")],
                             [8, 8, 8, 8, 4])
            owner = ("--db", db, "--cut", self.cut)
            page = json.loads(self.cli("inspect", *owner, "--audit", tool="frontier.py"))
            self.assertEqual(page["reserved"], 0)
            self.assertEqual([r["audit"] for r in page["rows"]], ["matched"] * 8)
            self.assertEqual(len({r["receipt"] for r in page["rows"]}), 8)
            results.append([{k: v for k, v in row.items() if k != "receipt"} for row in page["rows"]])
            history = json.loads(self.cli("history", *owner, tool="frontier.py"))["attempts"]
            self.assertEqual(len(history), 8)
            receipts = []
            for i in range(8):
                intent = digest(["nyestack.frontier-batch/1", digest(expected), i])
                row, = [item for item in history if item["intent"] == intent]
                self.assertEqual((row["worker"], row["generation"]), (workers[i % len(workers)], 1))
                self.assertEqual(row["receipt"], page["rows"][row["number"]]["receipt"])
                receipts.append([i, row["receipt"]])
            self.assertEqual(summary["receipts_sha256"], digest(receipts))
        self.assertEqual(*results)

    def test_inputs_and_grants_fail_before_effect(self):
        self.data["dispatch"]["per_host"] = 1
        self.cut = submit(self.db, self.data)["cut"]
        for bad in (dict(count=0), dict(count=True), dict(count=65), dict(cut=key("retired")),
                    dict(provider=key("other")), dict(authority="yes"), dict(solver="/tmp/untrusted"),
                    dict(workers=["w0", "w0"], count=2), dict(workers=["w0", "w2"], count=2),
                    dict(workers=["w0", "w1"], count=2), dict(workers=["w0", "private-worker"], count=2)):
            with self.subTest(bad=bad), self.assertRaises(Refusal):
                self.execute(self.plan(**bad))
        changed = self.root / "changed"
        changed.write_bytes(encode(self.plan(count=2)))
        err = self.cli("run", "--db", self.db, "--input", changed, "--pin", key(self.plan()), code=2)
        self.assertEqual(json.loads(err)["field"], "batch.input")
        self.assertNotIn(str(self.db).encode(), err)
        err = self.cli("plan", "--worker", "w0", "--cut", self.cut, "--count", "1", "--count", "2", code=2)
        self.assertIn(b"NYE-INPUT-001", err)
        self.assertEqual(store.history(self.db, self.cut)["attempts"], [])

    def test_process_death_after_issue_and_after_return(self):
        # Lose both replies in turn on the same assignment, then recover the single committed receipt.
        self.data["library"] = [self.data["library"][0]]
        self.cut = submit(self.db, self.data)["cut"]
        path = self.root / "batch"
        path.write_bytes(encode(self.plan()))
        program = """
import sys, os
sys.path.insert(0, sys.argv[1])
import frontier_batch as b
real = b.store.exchange
stage = sys.argv[2]
def intercept(path, worker, message, provider):
    response = real(path, worker, message, provider)
    if message['action'] == stage:
        os._exit(31)
    return response
b.store.exchange = intercept
sys.argv = sys.argv[2:]
sys.exit(b.main())
"""
        args = ("run", "--db", self.db, "--input", path, "--pin", key(self.plan()))
        for action in ("pull", "return"):
            proc = subprocess.run([sys.executable, "-IB", "-c", program, SCRIPTS, action, *args],
                                  cwd=self.root, capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, 31, proc.stderr)
            history = store.history(self.db, self.cut)["attempts"]
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0]["receipt"] is not None, action == "return")
        first = self.cli(*args)
        self.assertEqual(json.loads(first)["cumulative_charges"], 1)
        self.assertEqual(self.cli(*args), first)
        self.assertEqual(store.history(self.db, self.cut)["attempts"], history)

    def test_worker_unavailable_after_issue_resumes_the_same_lease(self):
        submit(self.db, self.data)
        body = self.plan()
        with patch.object(threading.Thread, "start", side_effect=RuntimeError("unavailable")):
            with self.assertRaisesRegex(Refusal, "batch.capacity"):
                self.execute(body)
        before, = store.history(self.db, self.cut)["attempts"]
        self.assertIsNone(before["receipt"])
        with patch.object(batch, "solve", work.solve):
            self.assertEqual(self.execute(body)["cumulative_charges"], 1)
        after, = store.history(self.db, self.cut)["attempts"]
        for field in ("seq", "generation", "issued", "expires", "intent", "worker"):
            self.assertEqual(before[field], after[field])
        self.assertIsNotNone(after["receipt"])

    def test_damaged_partial_inventory_stops_before_charge_or_solve(self):
        for field in ("receipt", "target", "page"):
            db = self.root / field
            submit(db, self.data)
            body = self.plan(count=2)
            message = frontier.request(self.cut, key([batch.SCHEMA, key(body), 0]), self.provider)
            reply = work.solve(store.exchange(db, "w0", message, self.provider))
            store.exchange(db, "w0", reply, self.provider)
            with store.transaction(db, write=True) as owner:
                if field == "receipt":
                    owner.execute("UPDATE attempts SET receipt=?", ("0" * 64,))
                elif field == "target":
                    owner.execute("UPDATE targets SET body=?", (encode({}),))
                else:
                    owner.execute("UPDATE pages SET body=?", (encode({}),))
            with self.subTest(field=field), patch.object(batch, "solve") as solver:
                with self.assertRaisesRegex(Refusal, "receipt|jobs"):
                    self.execute(body, db)
                solver.assert_not_called()
                with store.transaction(db) as owner:
                    self.assertEqual(store.current(owner)["spent"], 1)

    def test_two_live_assignments_refuse_second_owner_and_hide_credentials(self):
        submit(self.db, self.data)
        barrier = threading.Barrier(2, timeout=10)
        seen = []
        request = self.plan(count=2, workers=["w0", "w1"])

        def observe(argv, **options):
            packet = json.loads(options["input"])
            self.assertEqual(set(packet), {"schema", "state", "cut", "intent", "ticket", "fragment"})
            self.assertEqual(set(packet["fragment"]), {"signature", "fixed", "goal", "patterns"})
            self.assertEqual(set(options["env"]), {"PATH", "HOME", "TMPDIR"})
            self.assertEqual(list(Path(options["cwd"]).iterdir()), [])
            self.assertEqual(argv, [sys.executable, "-IB", SCRIPTS / "frontier.py", "solve"])
            seen.append(options["cwd"])
            barrier.wait()
            if packet["intent"] == key([batch.SCHEMA, key(request), 0]):
                self.assertEqual(store.inspect(self.db, self.cut)["reserved"], 2)
                with self.assertRaisesRegex(Refusal, "batch.owner"):
                    self.execute(request)
            barrier.wait()
            return SimpleNamespace(returncode=0, stdout=encode(work.solve(packet)) + b"\n")

        with patch.object(batch.subprocess, "run", side_effect=observe):
            status = self.execute(request)
        self.assertEqual(len(set(seen)), 2)
        self.assertEqual((status["state"], status["recorded"], status["audit_performed"]), ("incomplete", 2, False))

    def test_lease_recovery_against_one_slot_model(self):
        # All 24 orderings after the owner issued one lease but lost its reply.
        self.data["library"] = [self.data["library"][0]]
        self.data["dispatch"].update(lease_seconds=8, credits=1)
        for i, trace in enumerate(permutations(("expire", "return", "resume", "revoke"))):
            tick = 100
            db = self.root / f"ledger{i}"
            clock = SimpleNamespace(time=lambda: tick)
            with self.subTest(trace=trace), patch.object(store, "time", clock), \
                    patch.object(batch, "solve", work.solve):
                self.cut = submit(db, self.data)["cut"]
                body = self.plan()
                intent = digest([batch.SCHEMA, digest(body), 0])
                initial = frontier.request(self.cut, intent, self.provider)
                delayed = work.solve(store.exchange(db, "w0", initial, self.provider))
                recorded = expired = revoked = False
                for action in trace:
                    if action == "expire":
                        tick += 8
                        expired = True
                    elif action == "revoke":
                        after = update(self.data)
                        del after["dispatch"]["workers"]["w0"]
                        submit(db, after, self.cut)
                        revoked = True
                    elif action == "return":
                        if revoked or (expired and not recorded):
                            with self.assertRaises(Refusal):
                                store.exchange(db, "w0", delayed, self.provider)
                        else:
                            self.assertEqual(store.exchange(db, "w0", delayed, self.provider)["state"], "recorded")
                            recorded = True
                    elif revoked:
                        with self.assertRaises(Refusal):
                            self.execute(body, db)
                    else:
                        outcome = self.execute(body, db)
                        recorded = recorded or not expired
                        self.assertEqual(outcome["recorded"], int(recorded))
                        self.assertEqual(outcome["state"], "reproduced" if recorded else "incomplete")
                    attempt, = store.history(db, self.cut)["attempts"]
                    self.assertEqual(attempt["receipt"] is not None, recorded)
                    with store.transaction(db) as owner:
                        self.assertEqual(store.summary(owner)["charged"], 1)

    def test_no_extra_effect_from_worker_and_no_promotion_on_omitted_hits(self):
        self.data["dispatch"].update(credits=3, chunk=32)
        self.data["dispatch"]["workers"]["w0"]["slots"] = 2
        self.cut = submit(self.db, self.data)["cut"]
        req = self.plan(count=3)
        fake = frontier.request(self.cut, key("another"), self.provider)
        with patch.object(batch, "solve", return_value=fake), self.assertRaises(Refusal):
            self.execute(req)
        self.assertEqual(len(store.history(self.db, self.cut)["attempts"]), 1)
        with patch.object(batch, "solve", side_effect=lambda packet: dict(work.solve(packet), hits=[])):
            result = self.execute(req)
        self.assertEqual(result["state"], "incomplete")
        self.assertTrue(result["audit_performed"])
        self.assertEqual(result["first_gap"]["cause"], "missing-hits")
        self.assertEqual((result["recorded"], result["cumulative_charges"]), (3, 3))

    def test_changed_grant_and_budget_during_solve(self):
        submit(self.db, self.data)
        after = update(self.data)
        after["dispatch"]["credits"] = 1
        del after["dispatch"]["workers"]["w0"]

        def revoke(packet):
            submit(self.db, after, self.cut)
            return work.solve(packet)

        with patch.object(batch, "solve", revoke), self.assertRaisesRegex(Refusal, "grant"):
            self.execute(self.plan())
        previous, = store.history(self.db, self.cut)["attempts"]
        self.assertIsNone(previous["receipt"])
        current = self.execute(self.plan(cut=key(after), workers=["w1"]))
        self.assertEqual((current["returned"], current["stopped"], current["cumulative_charges"]),
                         (0, {"exhausted": 1}, 1))

    def test_empty_queue_is_not_a_reproduced_search(self):
        self.data["library"] = []
        self.cut = submit(self.db, self.data)["cut"]
        path = self.root / "empty"
        path.write_bytes(encode(self.plan()))
        status = json.loads(self.cli("run", "--db", self.db, "--input", path, "--pin", key(self.plan()), code=3))
        self.assertEqual((status["state"], status["recorded"], status["cumulative_charges"]), ("no-jobs", 0, 0))

    def test_budget_stop_and_retry(self):
        self.data["dispatch"].update(credits=2)
        self.cut = submit(self.db, self.data)["cut"]
        req = self.plan(count=4)
        with patch.object(batch, "solve", work.solve):
            for _ in range(2):
                status = self.execute(req)
                self.assertEqual((status["cumulative_charges"], status["stopped"]), (2, {"exhausted": 1}))
                self.assertEqual(status["state"], "incomplete")
        self.assertEqual(len(store.history(self.db, self.cut)["attempts"]), 2)


if __name__ == "__main__":
    unittest.main()
