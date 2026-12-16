"""Reference batch reservation service. Its only writer serializes a bounded unsigned batch and its receipt."""

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys

MAX = 2**64 - 1
SIZE = 4096


def number(value, label):
    if type(value) is not int or not 0 <= value <= MAX:
        raise ValueError(f"{label}: use an unsigned 64-bit integer. The request was not applied.")
    return value


def batch(free, requests):
    """The order of the test and subtraction rules out underflow even at the fixed-width boundary."""
    left = number(free, "free")
    if type(requests) is not list or len(requests) > SIZE:
        raise ValueError(f"requests: supply a list with at most {SIZE} entries")
    for i, q in enumerate(requests):
        number(q, f"requests[{i}]")
    for q in requests:
        if q > left:
            return None
        left -= q
    return left


def open_db(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("database: use a private regular file owned by the service in a trusted directory")
    return sqlite3.connect(path.as_uri() + "?mode=rw", isolation_level=None, uri=True, timeout=10)


def initialize(path, free):
    number(free, "free")
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(open_db(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE slot(id INTEGER PRIMARY KEY CHECK(id=1), epoch INTEGER NOT NULL, free TEXT NOT NULL)")
        db.execute("CREATE TABLE log(op TEXT PRIMARY KEY, request TEXT NOT NULL, receipt TEXT NOT NULL)")
        # TEXT round-trips the full unsigned range. SQLite INTEGER is signed.
        db.execute("INSERT INTO slot VALUES(1,0,?)", (str(free),))
        db.commit()
    return {"epoch": 0, "free": free}


def state(db):
    row = db.execute("SELECT epoch, free FROM slot WHERE id=1").fetchone()
    if not row or type(row[0]) is not int or not 0 <= row[0] < 2**63 or str(int(row[1])) != row[1]:
        raise ValueError("slot: restore a valid committed state before serving")
    return {"epoch": row[0], "free": number(int(row[1]), "stored balance")}


def reserve(path, epoch, op, requests):
    if type(epoch) is not int or not 0 <= epoch < 2**63 - 1 or not re.fullmatch("[a-z][a-z0-9-]{0,63}", op):
        raise ValueError("operation: supply a unique name and current nonnegative incrementable epoch")
    with closing(open_db(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        old = state(db)
        left = batch(old["free"], requests)
        request = json.dumps([epoch, requests], separators=(",", ":"))
        recorded = db.execute("SELECT request, receipt FROM log WHERE op=?", (op,)).fetchone()
        if recorded:
            if request != recorded[0]:
                raise ValueError("operation: conflicting replay. Retrieve the original request before retrying")
            return {**json.loads(recorded[1]), "replay": True}
        if old["epoch"] != epoch:
            raise ValueError("epoch: stale request. Read the current state and replan before applying")
        if left is not None:
            changed = db.execute("UPDATE slot SET free=?, epoch=epoch+1 WHERE id=1 AND epoch=?",
                                 (str(left), epoch))
            if changed.rowcount != 1:
                raise ValueError("slot: conditional write failed. Read the current state and replan")
        receipt = {"operation": op, "accepted": left is not None, "before": old, "after": state(db)}
        db.execute("INSERT INTO log VALUES(?,?,?)", (op, request, json.dumps(receipt)))
        db.commit()
        return {**receipt, "replay": False}


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--db", type=Path, required=True)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("init", allow_abbrev=False).add_argument("--free", type=int, required=True)
    sub.add_parser("status", allow_abbrev=False)
    act = sub.add_parser("reserve", allow_abbrev=False)
    act.add_argument("--epoch", type=int, required=True)
    act.add_argument("--operation", required=True)
    act.add_argument("--requests", required=True)
    a = p.parse_args()
    path = a.db.absolute()
    try:
        if a.action == "init":
            result = initialize(path, a.free)
        elif a.action == "status":
            with closing(open_db(path)) as db:
                result = state(db)
        else:
            result = reserve(path, a.epoch, a.operation, json.loads(a.requests))
        print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, sqlite3.Error, RecursionError) as exc:
        print(f"NYE-RESERVE-01 {path}: {exc}. Check status and retry only the identical operation.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
