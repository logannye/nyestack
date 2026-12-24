"""Controller-owned immutable objects and an append-only authority log for one project."""

from contextlib import closing, ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from runpy import run_path
import sqlite3
import stat
import tempfile

HERE = Path(__file__).resolve().parent
LOG = run_path(str(HERE / "session_store.py"))
LIMIT = 2 * 1024 * 1024
MAX_TOTAL = 32 * 1024 * 1024
ID = re.compile(r"[a-z][a-z0-9._-]{0,95}")
SHA = re.compile(r"[0-9a-f]{64}")


def need(predicate, where, repair):
    if not predicate:
        raise ValueError(f"{where}: {repair}")


def fields(obj, names, where):
    need(type(obj) is dict and set(obj) == set(names.split()), where, f"expected exactly {names}")


def key(value, where="id"):
    need(type(value) is str and ID.fullmatch(value), where, f"use an identifier matching {ID.pattern}")
    return value


def digest(value, where="digest"):
    need(type(value) is str and SHA.fullmatch(value) and value.strip("0"), where, "require a nonzero lowercase SHA-256")
    return value


def short(value, where):
    need(type(value) is str and 1 <= len(value) <= 4096 and value.isprintable() and value.strip() == value,
         where, "supply one explicit printable value of 1–4096 characters")
    return value


def integer(value, where):
    need(type(value) is int and 1 <= value < 2**63, where, "supply a positive 63-bit integer")
    return value


def unique(pairs):
    obj = {}
    for name, value in pairs:
        need(name not in obj, name, "remove the duplicate field and freeze the input again")
        obj[name] = value
    return obj


def no_float(_):
    raise ValueError("Use integers or exact rational strings. Floating values have no canonical representation here.")


def parse(data):
    value = json.loads(data.decode("utf-8"), object_pairs_hook=unique, parse_float=no_float, parse_constant=no_float)
    json.dumps(value, ensure_ascii=False).encode("utf-8")
    return value


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def sha(data):
    return sha256(data).hexdigest()


def identity(kind, value):
    return sha(encode(["nyestack", 1, kind, value]))


def read(path, limit=LIMIT):
    path = Path(path)
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_size <= limit, path, f"require a regular file up to {limit} bytes")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        need(os.path.samestat(before, os.fstat(stream.fileno())), path, "input changed during open. Freeze and retry")
        data = stream.read(limit + 1)
    need(0 < len(data) <= limit, path, "supply bounded nonempty bytes")
    return data


def private(folder, create=False):
    folder = Path(folder).absolute()
    if create:
        folder.mkdir(mode=0o700)
    info = folder.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_mode & 0o077 == 0 and info.st_uid == os.geteuid(), "store",
         "select a private local directory owned exclusively by the controller")
    return folder


def put(directory, data):
    """Install complete bytes without replacing an earlier object. Unreferenced files carry no authority."""
    need(0 < len(data) <= LIMIT, "blob", "supply nonempty evidence of at most 2 MiB")
    fingerprint = sha(data)
    dest = directory / fingerprint
    if not dest.exists():
        fd, path = tempfile.mkstemp(dir=directory)
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(data)
                out.flush()
                os.fsync(out.fileno())
            try:
                os.link(path, dest)
                handle = os.open(directory, os.O_RDONLY)
                try:
                    os.fsync(handle)
                finally:
                    os.close(handle)
            except FileExistsError:
                pass
        finally:
            os.unlink(path)
    need(read(dest) == data, fingerprint, "corrupt object. Restore into a clean directory before reuse")
    return fingerprint


def resolve(directory, fingerprint):
    name = digest(fingerprint)
    try:
        data = read(directory / name)
    except (ValueError, OSError) as exc:
        raise ValueError(f"{name}: missing or inaccessible bytes. Restore this artifact before replay.") from exc
    need(sha(data) == name, name, "modified bytes. Recover the exact artifact from a trusted manifest")
    return data


class Ledger:
    """The project owner alone runs these operations. The log is canonical. Every index is rebuilt on open."""

    def __init__(self, folder, initial=None):
        self.root = private(folder, initial is not None)
        self.objects = private(self.root / "objects", initial is not None)
        self.path = self.root / "history.db"
        init = None if initial is None else lambda _: initial
        self.token, self.events = LOG["transact"](self.path, None, init)
        self.index()

    @property
    def authority(self):
        with LOG["storage_errors"](self.path), closing(LOG["connect"](self.path, False)) as db:
            seed = db.execute("SELECT id FROM session").fetchone()[0]
            return identity("authority", seed.hex())

    def index(self):
        self.evidence, self.uses, self.revoked, self.reverse = {}, {}, {}, {}
        self.runs, self.requests = set(), set()
        self.policy = None
        self.policies = {}
        self.offers, self.closed, self.imports = {}, set(), {}
        self.slots, self.attempts, self.publications = {}, set(), {}
        registry = None
        for position, event in enumerate(self.events, start=1):
            tag = event.get("type")
            fields(event, "type id record", position)
            row, name = event["record"], event["id"]
            need(identity(tag, row) == name, position, "invalid record identity. Restore the trusted snapshot")
            if tag == "policy":
                need(self.policy is None or row["project"] == self.policy["project"], position, "project changed")
                self.epoch = position
                self.closed.update(self.offers)
                for slot in self.slots.values():
                    slot["phase"] = "retired"
                self.policy = row
                self.policies[name] = row
                self.policy_id = name
            elif tag == "offer":
                grant = identity("permission", row["permit"])
                need(not self.imports and grant not in self.offers and row["permit"]["sender_policy"] == self.policy_id,
                     grant, "do not recycle a grant or forward imported records")
                self.offers[grant] = row
            elif tag == "cancel":
                grant = digest(row["permission"])
                need(grant in self.offers and grant not in self.closed, grant, "select an active permission")
                self.closed.add(grant)
            elif tag in ("evidence", "import"):
                need((tag == "import") == ("origin" in row), name, "use the correct evidence record type")
                if tag == "import":
                    grant = identity("permission", row["origin"]["permit"])
                    need(not self.offers and grant not in self.imports and row["version"] == 2,
                         grant, "retain a distinct authorized grant per transfer")
                    self.imports[grant] = name
                need(name not in self.evidence and row["run"] not in self.runs, name, "duplicate evidence run")
                need(row["policy"] == self.policy_id and all(t in self.evidence for t in row["using"].values()),
                     name, "resolve earlier premises and the original policy")
                self.runs.add(row["run"])
                self.evidence[name] = row
                for item in dependencies(name, row):
                    self.reverse.setdefault(item, set()).add(name)
            elif tag == "use":
                need(row["request"] not in self.requests and row["policy"] == self.policy_id and
                     all(t in self.evidence for t in row["support"]), name, "duplicate request or missing premise")
                self.uses[name] = row
                self.requests.add(row["request"])
            elif tag == "project":
                if registry is None:
                    registry = run_path(str(HERE / "project_events.py"))
                registry["transition"](self.slots, self.attempts, self.publications, name, row, self.policy_id,
                                       self.evidence, self.revoked)
            elif tag == "withdraw":
                self.revoked[row["selector"]] = row["reason"]
            else:
                raise ValueError(f"event {position}: unknown record version or kind. Use a compatible reader.")
        need(self.policy is not None, "store", "initialize a controller-owned policy")

    def append(self, tag, row, validate=None):
        if tag == "project" and row.get("version") == 2:
            need(callable(validate), "project", "use adopt.py project to recheck version 2 inputs at the write fence")
        event = record(tag, row)
        need(len(self.events) < 10000 and len(encode(event)) <= LIMIT, tag, "split the project at a checked boundary")

        # Replay even a proposed event before commit. Malformed writes cannot strand an unreadable history.
        candidate = object.__new__(Ledger)
        candidate.events = [*self.events, event]
        candidate.index()

        def update(_):
            if validate:
                validate()
            return event

        # Hold a sender read lock across the receiving commit. A concurrent revocation must serialize
        # before validation or after the local effect. Never execute a remote operation here.
        origins = [self.evidence[r]["origin"] for r in row.get("support", []) if "origin" in self.evidence[r]]
        if tag == "import":
            origins.append(row["origin"])
        with LOG["storage_errors"](self.path), ExitStack() as locks:
            for source in sorted({v["path"] for v in origins}):
                path = private(source) / "history.db"
                db = locks.enter_context(closing(LOG["connect"](path, False)))
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("BEGIN")
                need(db.execute("PRAGMA journal_mode").fetchone() == ("delete",), "sender", "use rollback journaling")
                LOG["load"](db)
            self.token, self.events = LOG["transact"](self.path, self.token, update)
        self.index()
        return event["id"]

    def impact(self, selector):
        affected, pending = set(), [selector]
        while pending:
            matches = self.reverse.get(pending.pop(), set()) - affected
            affected.update(matches)
            pending.extend("evidence:" + value for value in matches)
        uses = {k: v["target"] for k, v in self.uses.items() if affected.intersection(v["support"])}
        publications = {k: v["destination"] for k, v in self.publications.items() if affected.intersection(v["support"])}
        return {"evidence": sorted(affected), "uses": uses, "publications": publications,
                "goals": sorted({self.evidence[k]["goal"] for k in affected})}

    def backup(self, folder):
        """Keep a full, rehashable, point-in-time snapshot in a separate private directory."""
        dest = private(folder, True)
        copies = private(dest / "objects", True)
        names = sorted({v for row in self.evidence.values() for v in row["files"].values()})
        for name in names:
            put(copies, resolve(self.objects, name))
        # SQLite's backup operation copies exactly one consistent, committed state.
        with closing(LOG["connect"](self.path, False)) as src, closing(sqlite3.connect(dest / "history.db")) as dst:
            src.backup(dst)
            need(LOG["load"](dst)[0] == self.token, "snapshot", "authority advanced. Capture again in a new directory")
        manifest = encode({"version": 1, "tip": self.token, "policy": self.policy_id, "objects": names,
                           "history": sha(read(dest / "history.db", MAX_TOTAL))})
        with (dest / "manifest.json").open("xb") as file:
            file.write(manifest)
        return {"manifest_sha256": sha(manifest), "tip": self.token, "objects": len(names)}


def record(tag, row):
    return {"type": tag, "id": identity(tag, row), "record": row}


def dependencies(name, row):
    refs = {"evidence:" + name, "claim:" + row["claim"], "issuer:" + row["issuer"],
            "checker:" + row["checker"], "route:" + row["route_sha256"], "policy:" + row["policy"]}
    if "origin" in row:
        permit = row["origin"]["permit"]
        refs.update({"permission:" + identity("permission", permit), "issuer:" + permit["issuer"]})
    refs.update("evidence:" + ref for ref in row["using"].values())
    refs.update("artifact:" + ref for ref in row["files"].values())
    refs.update("input:" + ref for ref in row["inputs"].values())
    return refs


def restore(folder, snapshot, expected, tip):
    """The caller pins a separately retained manifest and latest authoritative tip before recovery."""
    src = private(snapshot)
    raw = read(src / "manifest.json")
    need(sha(raw) == digest(expected), "manifest", "restore the controller's independently pinned snapshot")
    manifest = parse(raw)
    fields(manifest, "version tip policy objects history", "manifest")
    need(type(manifest["version"]) is int and manifest["version"] == 1 and manifest["tip"] == digest(tip),
         "tip", "recover the current history including withdrawals")
    db = read(src / "history.db", MAX_TOTAL)
    need(sha(db) == manifest["history"], "snapshot", "restore unmodified history bytes")
    dest = private(folder, True)
    objects = private(dest / "objects", True)
    for name in manifest["objects"]:
        put(objects, resolve(private(src / "objects"), name))
    # Check the original state before making the new history addressable.
    temp = dest / "pending.db"
    with temp.open("xb") as file:
        file.write(db)
        file.flush()
        os.fsync(file.fileno())
    with closing(LOG["connect"](temp, False)) as conn:
        observed, events = LOG["load"](conn)
    names = sorted({ref for e in events if e["type"] in ("evidence", "import") for ref in e["record"]["files"].values()})
    need(observed == tip and names == manifest["objects"], "restore", "reconcile all evidence bytes and current tip")
    temp.rename(dest / "history.db")
    ledger = Ledger(dest)
    need(ledger.policy_id == manifest["policy"], "restore", "use the correct policy")
    return ledger
