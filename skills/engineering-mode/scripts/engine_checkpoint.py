"""Compare or advance one disposable, project-local index of an approved observation export."""

import argparse
from contextlib import closing, contextmanager
import os
from pathlib import Path
import sqlite3
import stat
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_cut import EVENTS, ROWS, SCHEMA, Export, cold, marker
from engine_io import Refusal, decode, encode, exact, key, natural, pin, require

TABLES = {
    "cut": "CREATE TABLE cut (id INTEGER PRIMARY KEY CHECK(id=1), body BLOB NOT NULL)",
    "cells": "CREATE TABLE cells (k INTEGER PRIMARY KEY, revision INTEGER NOT NULL, value INTEGER)",
}
UPSERT = ("INSERT INTO cells VALUES (?,?,?) ON CONFLICT(k) DO UPDATE SET "
          "revision=excluded.revision,value=excluded.value WHERE excluded.revision>cells.revision")


def instant():
    return int(time.time())


def secure(path, create):
    """The controlling user must exclusively own this physical cache and its directory."""
    require(path.is_absolute() and path.resolve() == path and path.name == "observations.sqlite", "store",
            "Use an absolute, physical observations.sqlite path inside a dedicated private directory.")
    parent = path.parent.stat()
    require(stat.S_ISDIR(parent.st_mode) and parent.st_uid == os.getuid() and not parent.st_mode & 0o077,
            "store.directory", "Use an owner-only directory on the local filesystem.")
    if not path.exists():
        require(create, "store", "Supply a committed checkpoint or a fresh authorized initial operation.")
        return
    meta = path.lstat()
    require(stat.S_ISREG(meta.st_mode) and meta.st_uid == os.getuid() and meta.st_nlink == 1 and
            not meta.st_mode & 0o077 and meta.st_size <= 8 << 20, "store",
            "Use a private, bounded, unlinked SQLite cache. Rebuild a damaged cache in a new directory.")


@contextmanager
def transaction(path, write=False, create=False):
    secure(path, create)
    mode = "rwc" if create else "rw"
    with closing(sqlite3.connect(f"{path.as_uri()}?mode={mode}", uri=True, isolation_level=None, timeout=8)) as db:
        secure(path, False)
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            items = db.execute("SELECT type,name,sql FROM sqlite_schema ORDER BY name").fetchall()
            if create and not items:
                for statement in TABLES.values():
                    db.execute(statement)
            else:
                require(items == [("table", k, sql) for k, sql in sorted(TABLES.items())], "store.schema",
                        "Restore the exact two-table schema without triggers, views or alternate writers.")
            yield db
            db.execute("COMMIT")
        finally:
            if db.in_transaction:
                db.execute("ROLLBACK")


def inspect(db, export):
    records = db.execute("SELECT id,body FROM cut LIMIT 2").fetchall()
    cells = db.execute("SELECT k,revision,value FROM cells ORDER BY k LIMIT ?", (EVENTS+1,)).fetchall()
    require(len(cells) <= EVENTS, "store.cells", "Rebuild the bounded index from the intact export.")
    if not records:
        require(not cells, "store.cut", "Restore both the cut and its cells together.")
        return None, []
    require(len(records) == 1 and records[0][0] == 1 and type(records[0][1]) is bytes and len(records[0][1]) < 4096,
            "store.cut", "Supply one canonical checkpoint.")
    raw = records[0][1]
    h = decode(raw, "store.cut")
    exact(h, "scope epoch height prefix applied policy materialized token", "store.cut")
    for field in ("epoch", "height", "applied"):
        natural(h[field], "store.cut." + field)
    pin(h["policy"], "store.cut.policy")
    require(h["height"] <= min(ROWS, len(export.rows)) and h["epoch"] > 0, "store.height",
            "Restore a journal containing the entire prior row prefix.")
    rows = export.rows[:h["height"]]
    applied = h["applied"]
    require(applied <= sum(len(x["updates"]) for x in rows), "store.applied",
            "Restore a cut inside the earlier emitted events.")
    expected = cold(export.events[:applied])
    earlier = marker(export.head["scope"], h["epoch"], rows, applied, h["policy"], expected)
    require(encode(earlier) == raw, "store.prefix",
            "Restore the exact receiver, row prefix and approved cut. A sibling of equal height cannot continue.")
    require(encode(cells) == encode(expected), "store.cells",
            "Discard no deletions. Rebuild separately from the approved tape before use.")
    return earlier, cells


def compare(old, export, action):
    p, h = export.policy, export.head
    if old == h:
        return "verified" if action == "verify" else "known"
    require(action == "apply", "store.current", "Verify with the currently committed policy and exact export.")
    if old is None:
        require(p["parent"] is None, "parent", "Authorize initialization only for a fresh store.")
    else:
        require(old["token"] == p["parent"] and old["epoch"] < p["epoch"], "parent",
                "Re-read the actual parent and request a higher grant epoch.")
        require(old["applied"] <= h["applied"], "applied", "Resume from the saved cut or later.")
    return "advance"


def prepare(args, export):
    if args.store.exists():
        with transaction(args.store) as db:
            old, cells = inspect(db, export)
    else:
        secure(args.store, args.action == "apply" and export.policy["parent"] is None)
        old, cells = None, []
    compare(old, export, args.action)
    proof = export.check(old, cells, instant())
    return old, proof


def apply(db, export, original, action):
    old, _ = inspect(db, export)
    result = compare(old, export, action)
    if result == "advance":
        require(original == old, "parent", "Concurrent commit detected. Recheck the new parent and its grant.")
        first = old["applied"] if old else 0
        db.executemany(UPSERT, export.events[first:export.head["applied"]])
        db.execute("INSERT OR REPLACE INTO cut VALUES (1,?)", (encode(export.head),))
        current, _ = inspect(db, export)
        require(current == export.head, "store.commit", "Reconcile the applied suffix with independent cold replay.")
    export.recheck(instant)
    return result


def run(args):
    export = Export(args)
    export.recheck(instant)
    previous, proof = prepare(args, export)
    write = args.action == "apply"
    with transaction(args.store, write, write and previous is None) as db:
        result = apply(db, export, previous, args.action)
    with transaction(args.store) as db:
        final, _ = inspect(db, export)
        require(final == export.head, "store.readback", "A newer cut may have committed. Verify the current head.")
        export.recheck(instant)
    visible = [(k, r, v) for k, r, v in export.cells if v is not None]
    return dict(schema=SCHEMA, status=result, checkpoint=final, verification=proof, visible=key(visible),
                authority="none", effect="local observation cache only")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("apply", "verify"))
    for flag in ("store", "policy", "journal", "lean"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--pin", required=True)
    parser.add_argument("--lease", required=True)
    parser.add_argument("--trusted-local", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        sys.stdout.buffer.write(encode(run(args)) + b"\n")
        return 0
    except Refusal as exc:
        message = str(exc).replace("engine_read.py read", "engine_checkpoint.py verify")
    except (sqlite3.Error, OSError, ValueError, TypeError, KeyError, RecursionError, RuntimeError):
        message = "store: Restore the private files and verifier. Check the committed cut before any further write."
    print("NYE-CUT-01 no usable observation. " + message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
