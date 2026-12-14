"""Exercise the session store through independent processes and fresh connections."""

from contextlib import closing
from itertools import permutations, product
from pathlib import Path
from runpy import run_path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest


STORE = Path(__file__).resolve().parents[2] / "skills/engineering-mode/scripts/session_store.py"
transact = run_path(str(STORE))["transact"]
CHILD = """
import os, runpy, sqlite3, sys
from pathlib import Path
module, path, token, mode = sys.argv[1:]
tx = runpy.run_path(module)['transact']
if mode == 'race':
    db = sqlite3.connect(path, timeout=0)
    try:
        db.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as exc:
        if 'locked' not in str(exc):
            raise
    else:
        raise RuntimeError('no lock in the first callback')
    db.close()
    Path(path + '.ready').touch()
    try:
        tx(path, token, lambda _: {'loser': True})
    except ValueError as exc:
        if 'stale' in str(exc).lower():
            sys.exit(0)
        raise
    raise RuntimeError('both writers published')
if mode == 'before':
    connect = tx.__globals__['connect']
    def interrupt(*args):
        db = connect(*args)
        db.execute("PRAGMA cache_size=4")
        db.set_trace_callback(lambda sql: os._exit(41) if sql == 'COMMIT' else None)
        return db
    tx.__globals__['connect'] = interrupt
tx(path, token, lambda _: {'record': 'x' * 100000})
os._exit(42)
"""


class SessionStore(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'route ?#%.sqlite'
        self.initial = transact(self.path, None, lambda history: {"open": len(history)})
        self.token = self.initial[0]

    def command(self, mode):
        return [sys.executable, "-IB", "-c", CHILD, STORE, self.path, self.token, mode]

    def test_independent_writer_waits_then_loses(self):
        def winner(history):
            child = subprocess.Popen(self.command("race"))
            self.addCleanup(child.wait, 10)
            deadline = time.monotonic() + 8
            while not Path(str(self.path) + ".ready").exists():
                self.assertIsNone(child.poll())
                self.assertLess(time.monotonic(), deadline)
                time.sleep(0.01)
            self.child = child
            return {"winner": True}

        result = transact(self.path, self.token, winner)
        self.assertEqual(self.child.wait(timeout=10), 0)
        self.assertEqual(transact(self.path, None), result)
        self.assertEqual(result[1], [{"open": 0}, {"winner": True}])

    def test_process_exit_and_lost_reply(self):
        for mode, code in (("before", 41), ("after", 42)):
            with self.subTest(mode=mode):
                self.assertEqual(subprocess.run(self.command(mode), timeout=10).returncode, code)
                expected = [{"open": 0}]
                if mode == "after":
                    expected.append({"record": "x" * 100000})
                    with self.assertRaisesRegex(ValueError, "(?i)stale"):
                        transact(self.path, self.token, lambda _: self.fail("replayed a committed effect"))
                for _ in range(2):
                    self.assertEqual(transact(self.path, None)[1], expected)

    def test_two_writers_with_one_expected_version_in_both_orders(self):
        for order in permutations("ab"):
            for stops in product((False, True), repeat=2):
                path = self.path.with_name("".join(order) + str(stops))
                first, _ = transact(path, None, lambda _: {"start": True})
                accepted = []
                for name, stop in zip(order, stops):
                    def update(history):
                        if stop:
                            raise InterruptedError("simulated cancellation")
                        return {"name": name}

                    if accepted:
                        with self.assertRaisesRegex(ValueError, "(?i)stale"):
                            transact(path, first, update)
                    elif stop:
                        with self.assertRaises(InterruptedError):
                            transact(path, first, update)
                    else:
                        transact(path, first, update)
                        accepted.append({"name": name})
                self.assertEqual(transact(path, None)[1], [{"start": True}, *accepted])

    def test_token_and_path_identity(self):
        other = self.path.with_name("other")
        with self.assertRaises(ValueError):
            transact(other, self.token, lambda _: {})
        self.assertFalse(other.exists())
        token, _ = transact(other, None, lambda _: {"open": 0})
        self.assertRegex(token, "^[a-f0-9]{64}$")
        self.assertNotEqual(self.token, token)
        for stale in (self.token, None):
            with self.assertRaises(ValueError):
                transact(other, stale, lambda _: self.fail("invalid token reached callback"))
        link = other.with_name("alias")
        link.symlink_to(other)
        with self.assertRaises(ValueError):
            transact(link, None)
        self.assertEqual(transact(other, None), (token, [{"open": 0}]))

    def test_interrupted_creation_and_reserved_journal(self):
        other = self.path.with_name("other")
        journal = Path(str(other) + "-journal")
        journal.write_text("unrelated")
        with self.assertRaises(ValueError):
            transact(other, None, lambda _: {})
        self.assertFalse(other.exists())
        self.assertEqual(journal.read_text(), "unrelated")
        interrupted = other.with_name("interrupted")
        with self.assertRaises(ZeroDivisionError):
            transact(interrupted, None, lambda _: 1 / 0)
        with self.assertRaises(ValueError):
            transact(interrupted, None)
        with self.assertRaises(ValueError):
            transact(interrupted, None, lambda _: {})
        self.assertEqual(transact(self.path, None), self.initial)

    def test_aborted_and_invalid_events_leave_history_intact(self):
        def rewrite(history):
            history[0]["open"] = 1
            return {"new": True}

        for action in (rewrite, lambda _: [], lambda _: {"x": float("nan")}, lambda _: {0: "x"}):
            with self.assertRaises(ValueError):
                transact(self.path, self.token, action)
            self.assertEqual(transact(self.path, None), self.initial)

    def test_reject_changes_to_history_schema_or_version(self):
        for index, sql in enumerate(("UPDATE events SET body='{}'", "DELETE FROM events",
                                     "DELETE FROM session", "PRAGMA user_version=2", "CREATE TABLE other (x)")):
            path = self.path.with_name(str(index))
            start, _ = transact(path, None, lambda _: {"a": 1})
            token, _ = transact(path, start, lambda _: {"b": 2})
            with closing(sqlite3.connect(path)) as db:
                db.execute(sql)
                db.commit()
            with self.subTest(sql=sql), self.assertRaises(ValueError):
                transact(path, token, lambda _: self.fail("corrupted history reached callback"))
        broken = self.path.with_name("broken")
        for data in (b"", b"unrelated data", self.path.read_bytes()[:-256]):
            broken.write_bytes(data)
            with self.assertRaises(ValueError):
                transact(broken, None)
            self.assertEqual(broken.read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
