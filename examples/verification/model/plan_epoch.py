"""Replay delayed receipts and stale host approvals when an operator strengthens a plan without changing code."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import tempfile


HEAD, TREE = "unchanged-head-H", "unchanged-combined-tree-T"
PLANS = (("baseline",), ("baseline", "lease-adapter"))
DDL = """
CREATE TABLE plan(epoch INTEGER PRIMARY KEY, digest TEXT NOT NULL, required INTEGER NOT NULL);
CREATE TABLE authority(slot INTEGER PRIMARY KEY CHECK(slot=1), head TEXT, tree TEXT, epoch INTEGER, digest TEXT);
CREATE TABLE receipt(id TEXT PRIMARY KEY, head TEXT, tree TEXT, epoch INTEGER, digest TEXT, passed INTEGER);
CREATE TABLE acceptance(head TEXT, tree TEXT, epoch INTEGER, digest TEXT, receipt_id TEXT,
                        PRIMARY KEY(head, tree, epoch, digest));
"""
PUBLISH = """
INSERT INTO acceptance
SELECT r.head, r.tree, r.epoch, r.digest, r.id FROM receipt r
JOIN plan p ON (r.epoch,r.digest)=(p.epoch,p.digest)
JOIN authority a ON (r.head,r.tree,r.epoch,r.digest)=(a.head,a.tree,a.epoch,a.digest)
WHERE r.id=? AND (r.passed & p.required)=p.required ON CONFLICT DO NOTHING
"""
ACTIONABLE = """
SELECT x.epoch FROM acceptance x JOIN authority a
ON (x.head,x.tree,x.epoch,x.digest)=(a.head,a.tree,a.epoch,a.digest) ORDER BY x.epoch
"""


def digest(names):
    return sha256(json.dumps(["lease-demo-v1", *names], separators=(",", ":")).encode()).hexdigest()


def replay(path, *, early, head_only):
    with closing(sqlite3.connect(path, isolation_level=None)) as admin, closing(
            sqlite3.connect(path, isolation_level=None)) as observer:
        if admin.execute("PRAGMA journal_mode=WAL").fetchone() != ("wal",):
            raise RuntimeError("WAL unavailable")
        admin.executescript(DDL)
        e1, e2 = (digest(names) for names in PLANS)
        admin.executemany("INSERT INTO plan VALUES(?,?,?)", [(1, e1, 1), (2, e2, 3)])
        admin.execute("INSERT INTO authority VALUES(1,?,?,1,?)", (HEAD, TREE, e1))
        admin.execute("INSERT INTO receipt VALUES(?,?,?,1,?,1)", ("old", HEAD, TREE, e1))

        statement = PUBLISH
        lookup = ACTIONABLE
        if head_only:
            statement = statement.replace("(r.head,r.tree,r.epoch,r.digest)=(a.head,a.tree,a.epoch,a.digest)",
                                          "r.head=a.head")
            lookup = lookup.replace("(x.head,x.tree,x.epoch,x.digest)=(a.head,a.tree,a.epoch,a.digest)",
                                    "x.head=a.head")

        def visible():
            return [row[0] for row in observer.execute(lookup)]

        if observer.execute("SELECT epoch FROM authority").fetchone() != (1,):
            raise RuntimeError("E1 precheck never took place")
        before = observer.execute(statement, ("old",)).rowcount if early else None
        moved = admin.execute("UPDATE authority SET epoch=2,digest=? WHERE slot=1 AND epoch=1 AND digest=?",
                              (e2, e1)).rowcount
        if moved != 1:
            raise RuntimeError("assignment did not advance the plan")
        after = visible()
        delayed = observer.execute(statement, ("old",)).rowcount
        after_delayed = visible()

        admin.executemany("INSERT INTO receipt VALUES(?,?,?,2,?,?)", [
            ("partial", HEAD, TREE, e2, 1), ("complete", HEAD, TREE, e2, 3)])
        partial = observer.execute(statement, ("partial",)).rowcount
        full = observer.execute(statement, ("complete",)).rowcount
        return {"old_published_before_assignment": before, "visible_after_assignment": after,
                "old_publications_after_assignment": delayed, "visible_after_old_receipt": after_delayed,
                "partial_new_publications": partial, "earned_new_publications": full,
                "visible_after_earned_new_receipt": visible(),
                "retained_history_epochs": [r[0] for r in observer.execute("SELECT epoch FROM acceptance ORDER BY epoch")]}


def main():
    with tempfile.TemporaryDirectory(prefix="nyestack-plan-epoch-") as temp:
        root = Path(temp)
        items = {f"{policy}_{schedule}": replay(root / f"{policy}-{schedule}.db",
                                                 early=(schedule == "formerly_green"), head_only=(policy == "head_only"))
                 for policy in ("current_plan", "head_only") for schedule in ("formerly_green", "delayed")}
    for key, row in items.items():
        early = key.endswith("formerly_green")
        mutant = key.startswith("head_only")
        expected = {"old_published_before_assignment": 1 if early else None,
                    "visible_after_assignment": [1] if early and mutant else [],
                    "old_publications_after_assignment": int(mutant and not early),
                    "visible_after_old_receipt": [1] if mutant else [],
                    "partial_new_publications": 0, "earned_new_publications": 1,
                    "visible_after_earned_new_receipt": [1, 2] if mutant else [2],
                    "retained_history_epochs": [1, 2] if early or mutant else [2]}
        if row != expected:
            raise RuntimeError((key, row, expected))
    print(json.dumps({"sqlite_version": sqlite3.sqlite_version, "subject": [HEAD,TREE],
                      "successive_plan_digests": [digest(p) for p in PLANS], "schedules": items}, indent=2))


if __name__ == "__main__":
    main()
