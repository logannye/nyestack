"""A local synthetic recipient for the Recipient.lean contract.

Only use fresh fixtures in a trusted directory. Keys, controller calls, ticks
and roles are simulated inputs. This example supplies no authentication.
"""

import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from contextlib import closing


MAX_INT = (1 << 63) - 1
MAX_BYTES = 65536
WINDOW = 16
FIELDS = {
    "assign": {"writer", "expires"},
    "revoke": {"generation"},
    "submit": {"writer", "data", "width"},
    "status": {"data", "width"},
}
SCHEMA = """
CREATE TABLE jobs(
    job INTEGER PRIMARY KEY, principal INTEGER NOT NULL, tenant INTEGER NOT NULL,
    resource INTEGER NOT NULL, action INTEGER NOT NULL,
    clock INTEGER NOT NULL DEFAULT 0, generation INTEGER NOT NULL DEFAULT 0,
    worker INTEGER NOT NULL DEFAULT 0, attempt INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 0 CHECK (active IN (0,1)),
    expires INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE payloads(
    job INTEGER PRIMARY KEY REFERENCES jobs(job), width INTEGER NOT NULL CHECK(width>0),
    data BLOB NOT NULL CHECK(length(data) % width = 0 AND length(data) / width <= 4096)
);
CREATE TABLE records(
    job INTEGER NOT NULL REFERENCES payloads(job), ordinal INTEGER NOT NULL CHECK(ordinal>=0),
    part BLOB NOT NULL, PRIMARY KEY(job,ordinal)
);
CREATE TABLE effects(
    job INTEGER PRIMARY KEY REFERENCES payloads(job), tick INTEGER NOT NULL,
    generation INTEGER NOT NULL, worker INTEGER NOT NULL, attempt INTEGER NOT NULL,
    amount INTEGER NOT NULL CHECK(amount BETWEEN 0 AND 4096)
);
PRAGMA user_version=1;
"""


def require(condition, field, fix):
    if not condition:
        raise ValueError(f"{field}: NYE-A2-02 call refused. {fix} Retry the same job safely.")


def natural(value, name):
    require(type(value) is int and 0 <= value <= MAX_INT, name,
            "Use a nonnegative signed 64-bit integer.")
    return value


def vector(value, length, name):
    require(type(value) is list and len(value) == length, name,
            f"Supply exactly {length} integer identifiers.")
    return [natural(v, f"{name}[{i}]") for i, v in enumerate(value)]


def parse(raw):
    require(type(raw) is dict and type(raw.get("op")) is str and raw["op"] in FIELDS,
            "op", "Specify assign, revoke, submit or status.")
    fields = {"key", "tick", "op"} | FIELDS[raw["op"]]
    require(set(raw) == fields, "request", f"Use exactly {sorted(fields)}.")
    out = dict(raw)
    out["key"] = vector(raw["key"], 5, "key")
    if "writer" in raw:
        out["writer"] = vector(raw["writer"], 3, "writer")
    for name in ("tick", "expires", "generation", "width"):
        if name in raw:
            natural(raw[name], name)
    if "data" in raw:
        data = raw["data"]
        require(type(data) is str and len(data) <= 2 * MAX_BYTES and
                re.fullmatch(r"(?:[a-f0-9]{2})*", data), "data",
                "Use lowercase hexadecimal for up to 65536 bytes.")
        out["data"] = bytes.fromhex(data)
    return out


def decode(length, width):
    natural(length, "length")
    natural(width, "width")
    if not width:
        return None
    count, remainder = divmod(length, width)
    return count if not remainder and count <= 4096 else None


def _open(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw", uri=True,
                         timeout=2, isolation_level=None)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA synchronous=EXTRA")
        for key, expected in (("foreign_keys", 1), ("synchronous", 3), ("journal_mode", "delete")):
            if db.execute("PRAGMA " + key).fetchone()[0] != expected:
                raise sqlite3.DatabaseError("unexpected fixture settings")
        return db
    except (sqlite3.Error, ValueError):
        db.close()
        raise


def initialize(path, keys):
    require(type(keys) is list and 0 < len(keys) <= 1024, "keys",
            "Supply a nonempty list of up to 1024 owners.")
    clean = [vector(k, 5, "key") for k in keys]
    require(len({k[-1] for k in clean}) == len(clean), "job",
            "Give each logical operation a unique job number.")
    os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    with closing(_open(path)) as db:
        db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
        db.executemany("INSERT INTO jobs(principal,tenant,resource,action,job) VALUES (?,?,?,?,?)",
                       clean)
        db.execute("COMMIT")
    return {"reply": "ready"}


def _receipt(event, writer, tick, amount):
    return {"key": event["key"], "writer": writer, "tick": tick, "count": amount,
            "width": event["width"], "data": event["data"].hex()}


def _decide(db, event, hook):
    """All reads and writes here run under the same write transaction."""
    key, t, op = event["key"], event["tick"], event["op"]
    job = key[-1]
    s = db.execute("SELECT * FROM jobs WHERE job=?", (job,)).fetchone()
    if s is None or [s[k] for k in ("principal", "tenant", "resource", "action")] != key[:-1]:
        return {"reply": "denied"}
    if t < s["clock"]:
        return {"reply": "stale"}
    db.execute("UPDATE jobs SET clock=? WHERE job=?", (t, job))
    if op == "assign":
        revision = db.execute(
            "UPDATE jobs SET generation=?,worker=?,attempt=?,expires=?,active=1 "
            "WHERE job=? AND generation<? AND clock<?",
            (*event["writer"], event["expires"], job, event["writer"][0], event["expires"]))
        return {"reply": "assigned" if revision.rowcount else "denied"}
    if op == "revoke":
        revision = db.execute("UPDATE jobs SET active=0 WHERE job=? AND active AND generation=?",
                              (job, event["generation"]))
        return {"reply": "revoked" if revision.rowcount else "denied"}

    hook("control")
    width, data = event["width"], event["data"]
    n = decode(len(data), width)
    if n is None:
        return {"reply": "malformed"}
    old = db.execute("SELECT * FROM effects JOIN payloads USING (job) WHERE job=?", (job,)).fetchone()
    if old is not None:
        if t >= old["tick"] + WINDOW:
            return {"reply": "unresolved"}
        if (width, data) != (old["width"], old["data"]):
            return {"reply": "conflict"}
        writer = [old[k] for k in ("generation", "worker", "attempt")]
        return {"reply": "known", "receipt": _receipt(event, writer, old["tick"], old["amount"])}
    if op == "status":
        return {"reply": "missing"}

    writer = event["writer"]
    applied = db.execute(
        "INSERT INTO payloads(job,width,data) SELECT job,?,? FROM jobs WHERE "
        "principal=? AND tenant=? AND resource=? AND action=? AND job=? AND active=1 "
        "AND generation=? AND worker=? AND attempt=? AND clock < expires",
        (width, data, *key, *writer))
    if not applied.rowcount:
        return {"reply": "denied"}
    hook("payload")
    db.execute(
        "WITH RECURSIVE seq(i) AS (SELECT 0 WHERE ?>0 UNION ALL SELECT i+1 FROM seq WHERE i+1<?) "
        "INSERT INTO records SELECT job,i,substr(data,1+i*width,width) "
        "FROM payloads,seq WHERE job=?", (n, n, job))
    hook("index")
    db.execute("INSERT INTO effects VALUES (?,?,?,?,?,?)", (job, t, *writer, n))
    hook("effect")
    return {"reply": "stored", "receipt": _receipt(event, writer, t, n)}


def _execute(path, request, hook):
    event = parse(request)
    try:
        with closing(_open(path)) as db:
            db.execute("BEGIN IMMEDIATE")
            hook("lock")
            if db.execute("PRAGMA user_version").fetchone()[0] != 1:
                raise sqlite3.DatabaseError("unknown fixture version")
            response = _decide(db, event, hook)
            db.execute("COMMIT")
            hook("commit")
            return response
    except sqlite3.Error:
        # No blind second attempt. Even COMMIT or close may have lost the reply.
        return {"reply": "unresolved"}


def call(path, request):
    return _execute(path, request, lambda stage: None)


def _strict(pairs):
    value = dict(pairs)
    require(len(value) == len(pairs), "JSON", "Remove duplicate fields.")
    return value


def main(argv):
    try:
        require(len(argv) == 2 and argv[1] in ("create", "call"), "argv",
                "Run recipient.py DATABASE create|call with one JSON value on stdin.")
        raw = sys.stdin.buffer.read(262145)
        require(len(raw) <= 262144, "stdin", "Limit the request to 256 KiB.")
        body = json.loads(raw.decode("utf-8"), object_pairs_hook=_strict)
        answer = (initialize if argv[1] == "create" else call)(argv[0], body)
        print(json.dumps(answer, sort_keys=True), flush=True)
        return 0
    except (ValueError, OSError, sqlite3.Error, RecursionError) as exc:
        print(f"recipient: NYE-A2-03 no confirmed reply. {exc} Check the fixture and reconcile "
              "the existing job with status before submitting.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
