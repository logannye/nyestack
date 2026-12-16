"""Exercise the public operation, read durable effects independently, and demonstrate an unsafe split writer."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
from runpy import run_path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


S = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
API = S / "reservations.py"
CHECK = run_path(str(S / "check_reservations.py"))


class ReservationService(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "batch.db"

    def call(self, *args, refused=""):
        p = subprocess.run([sys.executable, "-IB", API, "--db", self.db, *args],
                           cwd=self.db.parent, timeout=20, capture_output=True, text=True)
        self.assertEqual(p.returncode, 2 if refused else 0, p.stderr)
        if refused:
            self.assertIn(refused, p.stderr)
            self.assertFalse(p.stdout)
            return None
        return json.loads(p.stdout)

    def submit(self, name, raw, refused="", epoch="0"):
        return self.call("reserve", "--epoch", epoch, "--operation", name, "--requests", raw, refused=refused)

    def state(self):
        with closing(sqlite3.connect(self.db)) as db:
            return db.execute("SELECT epoch,free,(SELECT count(*) FROM log) FROM slot").fetchall()

    def test_input_domain_repeats_exact_capacity_and_atomic_failure(self):
        self.call("init", "--free", "6")
        for bad in ("[7,true]", "[-1]", "null", "[0.0]", "[18446744073709551616]", "[1," * 12):
            self.submit("invalid", bad, "NYE-RESERVE-01")
        self.assertEqual(self.state(), [(0, "6", 0)])
        self.assertFalse(self.submit("partial", "[3,0,4]")["accepted"])
        self.assertEqual(self.state(), [(0, "6", 1)])
        self.assertTrue(self.submit("twice", "[3,0,3]")["accepted"])
        self.assertTrue(self.submit("twice", "[3,0,3]")["replay"])
        self.submit("twice", "[]", "conflicting replay")
        self.submit("late", "[]", "stale request")
        self.assertEqual(self.state(), [(1, "0", 2)])
        self.assertEqual(self.call("status"), {"free": 0, "epoch": 1})

    def test_lost_reply_conflict_and_aborted_journal(self):
        self.call("init", "--free", "8")
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("CREATE TRIGGER interrupt BEFORE INSERT ON log BEGIN SELECT RAISE(ABORT, 'offline'); END")
            db.commit()
        self.submit("buy", "[7]", "offline")
        self.assertEqual(self.state(), [(0, "8", 0)])
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("DROP TRIGGER interrupt")
            db.commit()
        with ThreadPoolExecutor(max_workers=2) as jobs:
            receipts = list(jobs.map(lambda _: self.submit("buy", "[7]"), range(2)))
        self.assertEqual(sorted(r["replay"] for r in receipts), [False, True])
        self.assertEqual(self.state(), [(1, "1", 1)])

    def test_split_writer_is_an_actual_counterexample_and_double_charge_is_detected(self):
        check = CHECK["replay"](API.read_bytes())
        self.assertEqual(check["comparisons"], 25209)
        self.assertEqual(check["transaction"]["committed"], 1)
        batch = run_path(str(API))["batch"]
        with self.assertRaisesRegex(ValueError, "free=1 requests="):
            CHECK["compare"](lambda free, requests: batch(free, requests + requests))
        # A split implementation could pass all value tests and still lose a debit.
        self.call("init", "--free", "6")
        with closing(sqlite3.connect(self.db, isolation_level=None)) as stale:
            old = int(stale.execute("SELECT free FROM slot").fetchone()[0])
            self.assertTrue(self.submit("first", "[4]")["accepted"])
            stale.execute("UPDATE slot SET free=?, epoch=epoch+1 WHERE id=1", (str(batch(old, [3])),))
        self.assertEqual(self.state(), [(2, "3", 1)])
        self.assertIsNone(batch(old, [4, 3]))
        with self.assertRaisesRegex(ValueError, "exact installed"):
            CHECK["replay"](API.read_bytes().replace(b"BEGIN IMMEDIATE", b"SELECT 1"))
