"""Black-box journeys, serialization schedules and modeled interruption points."""

from contextlib import closing
import json
from pathlib import Path
from runpy import run_path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parents[1] / "examples/verification/assurance"
SOURCE = HERE / "recipient.py"
API = run_path(str(SOURCE))
OBS = run_path(str(HERE / "observe.py"))
KEY = [1, 2, 3, 4, 5]
GRANT = {"op": "assign", "key": KEY, "tick": 1, "writer": [1, 6, 1], "expires": 12}
WRITE = {"op": "submit", "key": KEY, "tick": 3, "writer": [1, 6, 1],
         "width": 2, "data": "010203040506"}
CHECK = {"op": "status", "key": KEY, "tick": 3, "width": 2, "data": "010203040506"}
RECEIPT = {"key": KEY, "tick": 3, "writer": [1, 6, 1], "count": 3,
           "width": 2, "data": "010203040506"}
OLD = [[1, 2, 3, 4, 5, 1, 1, 6, 1, 1, 12], [], []]
NEW = [[1, 2, 3, 4, 5, 3, 1, 6, 1, 1, 12], [2, 1, 2, 3, 4, 5, 6],
       [1, 2, 3, 4, 5, 1, 6, 1, 3, 3, 2, 1, 2, 3, 4, 5, 6], [0, 1, 2], [1, 3, 4], [2, 5, 6]]
INTERRUPT = """
import json, os, runpy, sys
api = runpy.run_path(sys.argv[1])
def stop(stage):
    if stage == sys.argv[3]:
        os._exit(75)
answer = api["_execute"](sys.argv[2], json.loads(sys.stdin.buffer.read()), stop)
print(json.dumps(answer), flush=True)
stop("acknowledge")
"""


def command(db, name, value, ok=True):
    payload = value if isinstance(value, bytes) else json.dumps(value).encode()
    p = subprocess.run([sys.executable, "-IB", SOURCE, db, name], input=payload,
                       capture_output=True, timeout=15)
    if not ok and p.returncode == 2 and b"NYE-A2-" in p.stderr:
        return None
    if not ok or p.returncode:
        raise AssertionError((p.returncode, p.stdout, p.stderr))
    return json.loads(p.stdout)


def reopen(db):
    with closing(sqlite3.connect(db)) as con:
        if list(con.execute("PRAGMA integrity_check")) != [("ok",)]:
            raise AssertionError("damaged database")
        if list(con.execute("PRAGMA foreign_key_check")):
            raise AssertionError("orphan records")
    return OBS["grab"](db)


class Recipient(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.db = self.folder / "demo.db"

    def prepare(self, db):
        API["initialize"](db, [KEY])
        self.assertEqual(API["call"](db, GRANT), {"reply": "assigned"})
        self.assertEqual(reopen(db), OLD)

    def test_public_recovery_and_distinct_job(self):
        other = [1, 2, 3, 4, 6]
        self.assertEqual(command(self.db, "create", [KEY, other]), {"reply": "ready"})
        self.assertEqual(command(self.db, "call", GRANT), {"reply": "assigned"})
        self.assertEqual(command(self.db, "call", WRITE), {"reply": "stored", "receipt": RECEIPT})
        self.assertEqual(command(self.db, "call", CHECK), {"reply": "known", "receipt": RECEIPT})
        self.assertEqual(command(self.db, "call", WRITE), {"reply": "known", "receipt": RECEIPT})
        self.assertEqual(reopen(self.db), NEW)
        self.assertEqual(command(self.db, "call", dict(GRANT, key=other)), {"reply": "assigned"})
        second = command(self.db, "call", dict(WRITE, key=other))
        self.assertEqual(second, {"reply": "stored", "receipt": dict(RECEIPT, key=other)})
        self.assertEqual(OBS["grab"](self.db, 6)[3:], NEW[3:])
        self.assertEqual(reopen(self.db), NEW)

    def test_every_cut_and_second_recovery(self):
        stages = ["lock", "control", "payload", "index", "effect", "commit", "acknowledge"]
        for i, stage in enumerate(stages):
            with self.subTest(stage=stage):
                db = self.folder / (stage + ".db")
                self.prepare(db)
                p = subprocess.run([sys.executable, "-IB", "-c", INTERRUPT, SOURCE, db, stage],
                                   input=json.dumps(WRITE).encode(), capture_output=True, timeout=15)
                self.assertEqual(p.returncode, 75, p.stderr)
                self.assertEqual(bool(p.stdout), i == 6)
                if p.stdout:
                    self.assertEqual(json.loads(p.stdout), {"reply": "stored", "receipt": RECEIPT})
                for _ in range(2):
                    self.assertEqual(reopen(db), NEW if i >= 5 else OLD)
                want = {"reply": "known", "receipt": RECEIPT} if i >= 5 else {"reply": "missing"}
                self.assertEqual(command(db, "call", CHECK), want)
                answer = command(db, "call", WRITE)
                self.assertEqual(answer, {"reply": "known" if i >= 5 else "stored", "receipt": RECEIPT})
                self.assertEqual(reopen(db), NEW)

    def test_competing_writes_serialize_or_hold(self):
        self.prepare(self.db)
        contender = dict(WRITE, data="eeee")
        visited = []

        def conflict(stage):
            visited.append(stage)
            if stage != "effect":
                return
            self.assertEqual(OBS["grab"](self.db), OLD)
            with closing(sqlite3.connect(self.db, timeout=0, isolation_level=None)) as peer:
                with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                    peer.execute("BEGIN IMMEDIATE")
            self.assertEqual(API["call"](self.db, contender), {"reply": "unresolved"})

        self.assertEqual(API["_execute"](self.db, WRITE, conflict)["reply"], "stored")
        self.assertEqual(visited, ["lock", "control", "payload", "index", "effect", "commit"])
        self.assertEqual(API["call"](self.db, dict(CHECK, data="eeee")), {"reply": "conflict"})
        self.assertEqual(API["call"](self.db, contender), {"reply": "conflict"})
        self.assertEqual(reopen(self.db), NEW)

    def test_reassignment_before_stale_return_and_revocation(self):
        self.prepare(self.db)
        newer = [2, 7, 2]
        self.assertEqual(command(self.db, "call", dict(GRANT, tick=2, writer=newer))["reply"], "assigned")
        self.assertEqual(command(self.db, "call", WRITE)["reply"], "denied")
        self.assertEqual(reopen(self.db)[1:], [[], []])
        revoke = dict(key=KEY, tick=3, op="revoke", generation=2)
        self.assertEqual(command(self.db, "call", revoke)["reply"], "revoked")
        self.assertEqual(command(self.db, "call", dict(WRITE, writer=newer))["reply"], "denied")
        self.assertEqual(reopen(self.db)[1:], [[], []])

    def test_wire_and_natural_boundaries(self):
        self.prepare(self.db)
        bad = [dict(WRITE, tick=True), dict(WRITE, width=-1), dict(WRITE, width=1 << 63),
               dict(WRITE, key=KEY[:4]), dict(WRITE, writer=[1, 6, False]),
               dict(WRITE, data="a"), dict(WRITE, data="0A"), dict(WRITE, data="00" * 65537),
               dict(WRITE, extra=1), b'{"op":"status","op":"status"}', b'{}']
        for value in bad:
            self.assertIsNone(command(self.db, "call", value, False))
        self.assertEqual(reopen(self.db), OLD)
        for width in range(17):
            for length in (0, 1, 7, 8, 9, 16, 4096 * width, 4097 * width, (1 << 63) - 1):
                count = API["decode"](length, width)
                if count is None:
                    self.assertFalse(width and length % width == 0 and length <= 4096 * width)
                else:
                    self.assertGreater(width, 0)
                    self.assertEqual(width * count, length)
                    self.assertLessEqual(count, 4096)
        large = dict(WRITE, data="01" * 4096, width=1)
        self.assertEqual(command(self.db, "call", large)["receipt"]["count"], 4096)
        self.assertEqual(reopen(self.db)[3:], [[n, 1] for n in range(4096)])

    def test_missing_table_or_file_never_confirms(self):
        self.assertEqual(command(self.db, "call", CHECK), {"reply": "unresolved"})
        self.assertFalse(self.db.exists())
        self.prepare(self.db)
        with closing(sqlite3.connect(self.db)) as con:
            con.execute("DROP TABLE effects")
        self.assertEqual(command(self.db, "call", CHECK), {"reply": "unresolved"})
        self.assertEqual(command(self.db, "call", WRITE), {"reply": "unresolved"})

    def test_observer_detects_short_and_mixed_results(self):
        self.prepare(self.db)
        self.assertEqual(API["call"](self.db, WRITE)["reply"], "stored")
        self.assertEqual(reopen(self.db), NEW)
        with closing(sqlite3.connect(self.db, isolation_level=None)) as con:
            con.execute("UPDATE records SET part=X'eeee' WHERE ordinal=1")
            self.assertNotEqual(reopen(self.db), NEW)
            con.execute("DELETE FROM records WHERE ordinal=1")
        self.assertEqual(API["call"](self.db, CHECK)["reply"], "known")
        self.assertNotEqual(reopen(self.db), NEW)
        self.assertEqual(len(reopen(self.db)[3:]), 2)

    def test_frozen_sequences(self):
        result = OBS["compare"]()
        self.assertEqual((result["histories"], result["transitions"]), (392, 1456))
        self.assertEqual(result["trace_sha256"],
                         "0c2d9ae96855779227df8f0d5a5f975c0053e1264190a02ff3b92f33bafab517")


if __name__ == "__main__":
    unittest.main()
