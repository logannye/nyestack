"""One controller-owned history in a private local directory.

The token fences cooperating writers. It cannot authenticate a database or
detect restoration of a complete earlier copy. After a lost reply, read the
history before deciding whether another event is needed.
"""

from contextlib import closing, contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import stat


SCHEMA = (
    "CREATE TABLE events (position INTEGER PRIMARY KEY, body TEXT NOT NULL)",
    "CREATE TABLE session (id BLOB NOT NULL, tip TEXT NOT NULL)",
)


@contextmanager
def storage_errors(path):
    try:
        yield
    except (sqlite3.Error, OSError) as exc:
        raise ValueError(f"{path}: session unavailable ({exc}). Check the path and read status before retrying.") from exc


def encode(event):
    try:
        if isinstance(event, dict):
            body = json.dumps(event, sort_keys=True, separators=(",", ":"), allow_nan=False)
            if json.loads(body) == event:
                return body
    except (TypeError, ValueError, RecursionError):
        pass
    raise ValueError("Supply one JSON event object with string keys and finite values.")


def advance(token, body):
    return sha256(bytes.fromhex(token) + body.encode("ascii")).hexdigest()


def load(db):
    if (db.execute("PRAGMA user_version").fetchone() != (1,)
            or tuple(row[0] for row in db.execute("SELECT sql FROM sqlite_master ORDER BY name")) != SCHEMA
            or db.execute("PRAGMA quick_check").fetchall() != [("ok",)]):
        raise ValueError("Invalid routing session. Check the controller path and storage version.")
    rows = db.execute("SELECT id, tip FROM session").fetchall()
    if len(rows) != 1 or not isinstance(rows[0][0], bytes) or len(rows[0][0]) != 32:
        raise ValueError("Invalid session identity. Recover the controller's original database.")
    token = rows[0][0].hex()
    events = []
    for position, body in db.execute("SELECT position, body FROM events ORDER BY position"):
        try:
            event = json.loads(body)
            if position != len(events) + 1 or encode(event) != body:
                raise ValueError
        except (TypeError, ValueError, RecursionError) as exc:
            raise ValueError(f"Invalid event at position {position}. Recover the original database.") from exc
        token = advance(token, body)
        events.append(event)
    if not events or token != rows[0][1]:
        raise ValueError("Incomplete or changed session history. Recover the original database.")
    return token, events


def connect(path, create):
    for suffix in ("-journal", "-wal", "-shm"):
        sidecar = Path(str(path) + suffix)
        try:
            info = sidecar.lstat()
        except FileNotFoundError:
            continue
        if create or suffix != "-journal" or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError(f"{sidecar}: unexpected journal. Inspect the session and choose a private path.")
    if create:
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"{path}: use a regular session file without links in the private controller directory.")
    return sqlite3.connect(path.absolute().as_uri() + "?mode=rw", uri=True, isolation_level=None)


def transact(path, expected, update=None):
    """Read with expected=None. For a write, supply the observed token or None for exclusive creation.

    The callback runs under the write lock and must return one new event without
    mutating history or performing an external effect. An interrupted creation
    can leave an unusable file. Inspect it before choosing a fresh path.
    """
    if update is not None and not callable(update):
        raise ValueError("Supply a callable event producer.")
    create = expected is None and update is not None
    path = Path(path)
    with storage_errors(path):
        connection = connect(path, create)
    with closing(connection) as db:
        with storage_errors(path):
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA synchronous=EXTRA")
            db.execute("BEGIN IMMEDIATE" if update is not None else "BEGIN")
            if db.execute("PRAGMA journal_mode").fetchone() != ("delete",):
                raise ValueError("Use the original session database with rollback journaling.")
            if create:
                db.execute("PRAGMA user_version=1")
                for statement in SCHEMA:
                    db.execute(statement)
                token, events = os.urandom(32).hex(), []
                db.execute("INSERT INTO session VALUES (?, ?)", (bytes.fromhex(token), token))
            else:
                token, events = load(db)
                if (update is not None or expected is not None) and expected != token:
                    raise ValueError("Rejected stale session token. Read status and reconcile the current history.")
        if update is not None:
            original = [encode(event) for event in events]
            body = encode(update(events))
            if [encode(event) for event in events] != original:
                raise ValueError("History is immutable. Return one new event and leave prior events unchanged.")
            token = advance(token, body)
            with storage_errors(path):
                db.execute("INSERT INTO events VALUES (?, ?)", (len(events) + 1, body))
                db.execute("UPDATE session SET tip=?", (token,))
            events.append(json.loads(body))
        with storage_errors(path):
            db.execute("COMMIT")
        return token, events


def publish_once(path, expected, prepare):
    """The append is the local effect. A missed reply is reconciled by reading the operation from history."""
    if type(expected) is not str or len(expected) != 64:
        raise ValueError("Provide the controller's current session token before publication.")

    def write(events):
        event = prepare(events)
        if event.get("kind") != "publish" or not event.get("operation"):
            raise ValueError("Publish a single named use decision.")
        if any(e.get("operation") == event["operation"] for e in events if e["kind"] == "publish"):
            raise ValueError("Operation already recorded. Read history before retrying.")
        return event

    token, history = transact(path, expected, write)
    return {"token": token, "entry": history[-1], "position": len(history)}
