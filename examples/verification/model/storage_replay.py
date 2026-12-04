"""Replay four publication schedules through independent SQLite connections on a private WAL database.

The candidate writes no SQL. The publisher owns the conditional insert and its input tables.
This is a local design fixture for transaction semantics, not a distributed storage adapter.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier


DDL = """
CREATE TABLE slot(id INTEGER PRIMARY KEY CHECK (id=1), target TEXT NOT NULL,
                  epoch INTEGER NOT NULL, live INTEGER NOT NULL CHECK(live IN (0,1)),
                  required_mask INTEGER NOT NULL);
CREATE TABLE evidence(epoch INTEGER PRIMARY KEY, subject TEXT NOT NULL, pass_mask INTEGER NOT NULL);
CREATE TABLE accepted(target TEXT PRIMARY KEY, epoch INTEGER NOT NULL);
"""

PUBLISH = """
INSERT INTO accepted(target, epoch)
SELECT s.target, e.epoch FROM slot s JOIN evidence e ON e.epoch=:epoch
WHERE s.id=1 AND s.live=1 AND s.epoch=e.epoch AND s.target=e.subject
  AND (e.pass_mask & s.required_mask)=s.required_mask
ON CONFLICT(target) DO NOTHING
"""


def connect(path):
    return sqlite3.connect(path, timeout=5.0, isolation_level=None)


def publish(path, epoch, statement=PUBLISH):
    with closing(connect(path)) as db:
        return db.execute(statement, {"epoch": epoch}).rowcount


def race_duplicate(path, epoch):
    ready = Barrier(2)

    def contender():
        with closing(connect(path)) as db:
            ready.wait(timeout=5)
            return db.execute(PUBLISH, {"epoch": epoch}).rowcount

    with ThreadPoolExecutor(max_workers=2) as workers:
        attempts = [workers.submit(contender) for _ in range(2)]
        return sorted(f.result(timeout=10) for f in attempts)


def exercise(root):
    path = root / "demo.sqlite"
    with closing(connect(path)) as admin:
        journal = admin.execute("PRAGMA journal_mode=WAL").fetchone()[0]
        if journal != "wal":
            raise RuntimeError("the replay requires WAL mode")
        admin.executescript(DDL)
        admin.execute("INSERT INTO slot VALUES(1,'A@base0',1,1,1)")
        admin.execute("INSERT INTO evidence VALUES(1,'A@base0',1)")
        with closing(connect(path)) as old:
            precheck = old.execute("SELECT epoch, live FROM slot").fetchone()
        admin.execute("UPDATE slot SET live=0")
        expired = publish(path, 1)
        admin.execute("UPDATE slot SET epoch=2, live=1")
        superseded = publish(path, 1)
        broken_fence = publish(path, 1, PUBLISH.replace("AND s.epoch=e.epoch ", ""))
        admin.execute("DELETE FROM accepted")

        admin.execute("INSERT INTO evidence VALUES(2,'A@base0',1)")
        admin.execute("UPDATE slot SET target='A@base1'")
        stale_subject = publish(path, 2)
        broken_subject = publish(path, 2, PUBLISH.replace("AND s.target=e.subject", ""))
        admin.execute("DELETE FROM accepted")

        admin.execute("UPDATE slot SET target='(A+B)@base1', epoch=3, required_mask=3")
        admin.execute("INSERT INTO evidence VALUES(3,'(A+B)@base1',1)")
        missed_overlap = publish(path, 3)
        admin.execute("UPDATE evidence SET pass_mask=3 WHERE epoch=3")
        duplicate = race_duplicate(path, 3)
        rows = admin.execute("SELECT target, epoch FROM accepted").fetchall()
        return {"journal_mode": journal, "eligible_precheck_epoch_and_live": list(precheck),
                "expired_grant_effects": expired, "superseded_grant_effects": superseded,
                "stale_subject_effects": stale_subject, "missing_overlap_effects": missed_overlap,
                "duplicate_attempt_effects_sorted": duplicate, "final_acceptance_rows": [list(r) for r in rows],
                "mutants": {"without_epoch_match_stale_effects": broken_fence,
                            "without_subject_match_stale_effects": broken_subject}}


def main():
    with tempfile.TemporaryDirectory(prefix="nyestack-model-") as d:
        result = exercise(Path(d))
    expected = {"journal_mode": "wal", "eligible_precheck_epoch_and_live": [1, 1],
                "expired_grant_effects": 0, "superseded_grant_effects": 0, "stale_subject_effects": 0,
                "missing_overlap_effects": 0, "duplicate_attempt_effects_sorted": [0, 1],
                "final_acceptance_rows": [["(A+B)@base1", 3]],
                "mutants": {"without_epoch_match_stale_effects": 1, "without_subject_match_stale_effects": 1}}
    if result != expected:
        raise RuntimeError(result)
    print(json.dumps({"sqlite_version": sqlite3.sqlite_version, "observations": result}, indent=2))


if __name__ == "__main__":
    main()
