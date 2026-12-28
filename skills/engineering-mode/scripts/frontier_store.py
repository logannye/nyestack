"""Single-owner, host-local frontier log. Workers exchange typed messages and never open this file."""

from contextlib import closing, contextmanager
import fcntl
import os
from pathlib import Path
import secrets
import sqlite3
import stat
import tempfile
import time

import frontier_plan as plan
from engine_io import decode, encode, exact, key, pin, require, sha
from frontier_work import WIRE, check_hits, search


DDL = """
CREATE TABLE head (id INTEGER PRIMARY KEY CHECK(id=1), cut TEXT, provider TEXT, capacity INTEGER,
  per_host INTEGER, seconds INTEGER, retries INTEGER, credits INTEGER, spent INTEGER, changed INTEGER,
  clock INTEGER);
CREATE TABLE cuts (cut TEXT PRIMARY KEY, epoch INTEGER UNIQUE, parent TEXT, original BLOB,
  projection BLOB, wake BLOB);
CREATE TABLE identities (version TEXT PRIMARY KEY, meaning TEXT, last_cut TEXT, state TEXT);
CREATE TABLE grants (cut TEXT, worker TEXT, host TEXT, slots INTEGER, PRIMARY KEY(cut,worker));
CREATE TABLE targets (cut TEXT, gid TEXT, body BLOB, PRIMARY KEY(cut,gid));
CREATE TABLE pages (cut TEXT, page TEXT, body BLOB, PRIMARY KEY(cut,page));
CREATE TABLE suppliers (cut TEXT, version TEXT, page TEXT, PRIMARY KEY(cut,version));
CREATE TABLE jobs (cut TEXT, number INTEGER, gid TEXT, page TEXT, tries INTEGER DEFAULT 0,
  state TEXT DEFAULT 'waiting', ticket TEXT, expires INTEGER, host TEXT, worker TEXT,
  PRIMARY KEY(cut,number));
CREATE INDEX pending ON jobs(cut,state,number);
CREATE INDEX leased ON jobs(cut,state,expires);
CREATE INDEX by_page ON jobs(cut,page,number);
CREATE TABLE attempts (worker TEXT, intent TEXT, cut TEXT, host TEXT, number INTEGER, generation INTEGER,
  issued INTEGER, expires INTEGER, ticket TEXT UNIQUE, result BLOB, receipt TEXT, recorded INTEGER,
  PRIMARY KEY(worker,intent), UNIQUE(cut,number,generation));
CREATE TABLE reservations (ticket TEXT PRIMARY KEY, host TEXT, worker TEXT, expires INTEGER);
CREATE INDEX occupied ON reservations(expires);
CREATE TABLE usage (level TEXT, name TEXT, n INTEGER CHECK(n>=0), PRIMARY KEY(level,name));
"""


def physical(path, new=False):
    path = Path(path).absolute()
    directory = path.parent
    info = directory.stat()
    require(directory.resolve(strict=True) == directory and info.st_uid == os.getuid()
            and stat.S_ISDIR(info.st_mode) and not info.st_mode & 0o077, "db.directory",
            "Use a private owner directory, mode 0700, on the controller's local disk without links.")
    if not new:
        meta = path.lstat()
        require(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1 and meta.st_uid == os.getuid()
                and not meta.st_mode & 0o077, "db", "Use the owner's private regular ledger without links.")
    return path


@contextmanager
def transaction(path, *, write=False, setup=False):
    """No remote locks. Each decision sees the current head under a single local transaction."""
    uri = physical(path).as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True, isolation_level=None, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA synchronous=EXTRA")
        if setup:
            db.executescript(DDL)
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
        db.commit()


def one(db, sql, *args):
    return db.execute(sql, args).fetchone()


def current(db):
    return one(db, "SELECT * FROM head WHERE id=1")


def now(db, head):
    value = int(time.time())
    require(value >= head["clock"], "clock",
            "Reconcile the controller clock before resuming. Never accept a worker timestamp.")
    if value > head["clock"]:
        db.execute("UPDATE head SET clock=? WHERE id=1", (value,))
    return value


def original(db, cut):
    pin(cut, "cut")
    row = one(db, "SELECT original FROM cuts WHERE cut=?", cut)
    require(row and sha(row[0]) == cut, "cut", "Select an existing intact manifest by its exact file digest.")
    return decode(row[0], "input")


def remember(db, versions, parent, cut):
    for version, (meaning, state) in versions.items():
        prior = one(db, "SELECT * FROM identities WHERE version=?", version)
        if prior:
            require(prior["meaning"] == meaning and prior["last_cut"] == parent
                    and (prior["state"] != "withdrawn" or state == "withdrawn"), "version",
                    "Restore changed, omitted or withdrawn declarations only under fresh version IDs.")
        db.execute("INSERT OR REPLACE INTO identities VALUES (?,?,?,?)", (version, meaning, cut, state))


def install(db, raw, expected, spec, prepared, wake):
    info, versions, (targets, pages, jobs) = prepared
    cut = sha(raw)
    head = current(db)
    if head and head["cut"] == cut:
        return summary(db)
    require((head["cut"] if head else None) == expected, "expect",
            "Read the current cut. Rebuild the new manifest against that exact parent.")
    policy = spec["dispatch"]
    spent = head["spent"] if head else 0
    require(policy["credits"] >= spent, "dispatch.credits", "Retain all prior charges across generations.")
    remember(db, versions, expected, cut)
    db.execute("INSERT INTO cuts VALUES (?,?,?,?,?,?)",
               (cut, info["epoch"], expected, raw, encode(info), encode(wake)))
    db.executemany("INSERT INTO grants VALUES (?,?,?,?)",
                   ((cut, w, g["host"], g["slots"]) for w, g in policy["workers"].items()))
    db.executemany("INSERT INTO targets VALUES (?,?,?)", ((cut, g, encode(t)) for g, t in targets.items()))
    db.executemany("INSERT INTO pages VALUES (?,?,?)", ((cut, p, encode(d)) for p, d in pages.items()))
    db.executemany("INSERT INTO suppliers VALUES (?,?,?)",
                   ((cut, v, p) for p, d in pages.items() for v in d["versions"]))
    db.executemany("INSERT INTO jobs(cut,number,gid,page) VALUES (?,?,?,?)",
                   ((cut, i, g, p) for i, (g, p) in enumerate(jobs)))
    clock = now(db, head) if head else int(time.time())
    db.execute("INSERT OR REPLACE INTO head VALUES (1,?,?,?,?,?,?,?,?,?,?)",
               (cut, spec["view"]["provider"], policy["capacity"], policy["per_host"],
                policy["lease_seconds"], policy["max_attempts"], policy["credits"], spent,
                1 + (head["changed"] if head else 0), clock))
    return summary(db)


def load(path, raw, digest, provider, expected=None):
    """The owner serializes first publication on this host. Replacement compares the prepared parent again at commit."""
    pin(digest, "pin")
    require(len(raw) <= plan.MAX_INPUT and sha(raw) == digest, "input",
            "Use the exact approved bytes and recheck the manifest digest.")
    spec = decode(raw, "input")
    prepared = plan.prepare(spec, provider)
    path = physical(path, new=True)
    if path.exists() or expected is not None:
        with transaction(path) as db:
            if current(db)["cut"] == digest:
                return summary(db)
            require(current(db)["cut"] == expected, "expect", "Supply the active cut before advancing.")
            previous = original(db, expected)
        wake = plan.advance(previous, spec)
        with transaction(path, write=True) as db:
            return install(db, raw, expected, spec, prepared, wake)
    with tempfile.TemporaryDirectory(dir=path.parent) as scratch:
        private = Path(scratch) / "new"
        private.touch(mode=0o600, exist_ok=False)
        with transaction(private, write=True, setup=True) as db:
            result = install(db, raw, None, spec, prepared, [])
        # Publish a closed, complete ledger under the local directory lock.
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            require(not os.path.lexists(path), "db", "Read the existing owner's status before retrying.")
            os.rename(private, path)
            os.fsync(fd)
        finally:
            os.close(fd)
        return result


def summary(db):
    head = current(db)
    cut = head["cut"]
    epoch = one(db, "SELECT epoch FROM cuts WHERE cut=?", cut)[0]
    total = one(db, "SELECT count(*) FROM jobs WHERE cut=?", cut)[0]
    clock = max(head["clock"], int(time.time()))
    held = one(db, "SELECT count(*) FROM reservations WHERE expires>?", clock)[0]
    return dict(schema=plan.SCHEMA, cut=cut, epoch=epoch, jobs=total, charged=head["spent"],
                reserved=held, capacity=head["capacity"],
                remaining=head["credits"] - head["spent"], revision=head["changed"], authority="none")


def permit(db, worker, message, provider):
    head = current(db)
    grant = one(db, "SELECT * FROM grants WHERE cut=? AND worker=?", head["cut"], worker)
    require(grant and head["provider"] == provider and message["cut"] == head["cut"], "grant",
            "Confirm the worker, current scope, provider and cut with the operator.")
    prior = one(db, "SELECT * FROM attempts WHERE worker=? AND intent=?", worker, message["intent"])
    require(prior is None or prior["cut"] == head["cut"], "intent", "Use a fresh intent after a cut change.")
    return head, grant, prior


def reply(message, state, **fields):
    return dict(schema=WIRE, cut=message["cut"], intent=message["intent"], state=state, **fields)


def fragment(db, cut, number):
    row = one(db, """SELECT t.body, p.body FROM jobs j
              JOIN targets t ON t.cut=j.cut AND t.gid=j.gid
              JOIN pages p ON p.cut=j.cut AND p.page=j.page
              WHERE j.cut=? AND j.number=?""", cut, number)
    page = decode(row[1], "page")
    return dict(decode(row[0], "target"), patterns=page["patterns"]), page["versions"]


def assigned(db, message, attempt, clock):
    if attempt["receipt"]:
        return reply(message, "recorded", receipt=attempt["receipt"], authority="none")
    if clock >= attempt["expires"]:
        return reply(message, "expired")
    target, _ = fragment(db, attempt["cut"], attempt["number"])
    return reply(message, "assigned", ticket=attempt["ticket"], fragment=target)


def pools(record):
    return (("worker", record["worker"]), ("host", record["host"]), ("scope", ""))


def release(db, reservation):
    removed = db.execute("DELETE FROM reservations WHERE ticket=?", (reservation["ticket"],))
    require(removed.rowcount == 1, "reservation", "Reconcile this ticket against the owner log.")
    changed = db.executemany("UPDATE usage SET n=n-1 WHERE level=? AND name=?", pools(reservation))
    require(changed.rowcount == 3, "usage", "Reconcile the host, worker and scope charges.")


def saturated(db, head, grant, clock):
    # Expire each slot once. A new cut fences old results without resetting physical reservations.
    for slot in db.execute("SELECT * FROM reservations WHERE expires<=?", (clock,)).fetchall():
        release(db, slot)
    limits = (grant["slots"], head["per_host"], head["capacity"])
    for pool, cap in zip(pools(grant), limits):
        charged = one(db, "SELECT n FROM usage WHERE level=? AND name=?", *pool)
        if charged and charged[0] >= cap:
            return True
    return False


def pull(db, worker, message, provider):
    head, grant, prior = permit(db, worker, message, provider)
    clock = now(db, head)
    if prior:
        return assigned(db, message, prior, clock)
    if message["action"] == "lookup":
        return reply(message, "unknown")
    if head["spent"] >= head["credits"]:
        return reply(message, "exhausted")
    if saturated(db, head, grant, clock):
        return reply(message, "busy")
    cut = head["cut"]
    job = one(db, "SELECT * FROM jobs WHERE cut=? AND state='waiting' ORDER BY number LIMIT 1", cut)
    if job is None:
        job = one(db, """SELECT * FROM jobs WHERE cut=? AND state='leased' AND expires<=? AND tries<?
                      ORDER BY expires,number LIMIT 1""", cut, clock, head["retries"])
    if job is None:
        outstanding = one(db, "SELECT 1 FROM jobs WHERE cut=? AND state='leased' AND expires>? LIMIT 1",
                          cut, clock)
        abandoned = one(db, "SELECT 1 FROM jobs WHERE cut=? AND state='leased' LIMIT 1", cut)
        return reply(message, "busy" if outstanding else "incomplete" if abandoned else "empty")
    ticket = secrets.token_hex(32)
    due = clock + head["seconds"]
    slot = job["number"]
    db.execute("""UPDATE jobs SET tries=tries+1,state='leased',ticket=?,expires=?,host=?,worker=?
               WHERE cut=? AND number=?""", (ticket, due, grant["host"], worker, cut, slot))
    db.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?,?,?,?,NULL,NULL,NULL)",
               (worker, message["intent"], cut, grant["host"], slot, job["tries"] + 1, clock, due, ticket))
    db.execute("INSERT INTO reservations VALUES (?,?,?,?)", (ticket, grant["host"], worker, due))
    db.executemany("""INSERT INTO usage VALUES (?,?,1)
                   ON CONFLICT(level,name) DO UPDATE SET n=n+1""", pools(grant))
    db.execute("UPDATE head SET spent=spent+1, changed=changed+1 WHERE id=1")
    target, _ = fragment(db, cut, slot)
    return reply(message, "assigned", ticket=ticket, fragment=target)


def binding(db, worker, message, provider):
    head, _, prior = permit(db, worker, message, provider)
    require(prior and prior["ticket"] == message["ticket"], "ticket",
            "Look up the original intent on its assigned worker. Keep retries byte-equivalent.")
    if prior["result"] is not None:
        require(prior["result"] == encode(message["hits"]), "return",
                "Preserve the recorded attempt. A different payload requires owner review.")
    return head, prior


def finish(path, worker, message, provider):
    # Check a bounded immutable copy outside the exclusive section. Repeat every mutable predicate inside it.
    with transaction(path) as db:
        _, prior = binding(db, worker, message, provider)
        if prior["receipt"]:
            return assigned(db, message, prior, 0)
        target, _ = fragment(db, prior["cut"], prior["number"])
    result = check_hits(target, message["hits"])
    receipt = key([WIRE, worker, message["cut"], message["intent"], message["ticket"], result])
    with transaction(path, write=True) as db:
        head, attempt = binding(db, worker, message, provider)
        if attempt["receipt"]:
            return assigned(db, message, attempt, 0)
        clock = now(db, head)
        updated = db.execute("""UPDATE jobs SET state='returned' WHERE cut=? AND number=? AND ticket=?
                             AND state='leased' AND tries=? AND expires>?""",
                             (head["cut"], attempt["number"], attempt["ticket"], attempt["generation"], clock))
        require(updated.rowcount == 1, "lease", "Discard the expired or replaced return. Look up the current intent.")
        release(db, attempt)
        db.execute("UPDATE attempts SET result=?, receipt=?, recorded=? WHERE ticket=?",
                   (encode(message["hits"]), receipt, clock, message["ticket"]))
        db.execute("UPDATE head SET changed=changed+1 WHERE id=1")
        return reply(message, "recorded", receipt=receipt, authority="none")


def exchange(path, worker, message, provider):
    """worker is bound by the controller's authenticated transport. It never comes from the wire."""
    plan.actor(worker, "worker")
    require(type(message) is dict and message.get("schema") == WIRE
            and message.get("action") in ("pull", "lookup", "return"), "wire", "Check the protocol and action.")
    for name in ("cut", "intent"):
        pin(message.get(name), name)
    if message["action"] == "return":
        exact(message, "schema action cut intent ticket hits", "wire")
        pin(message["ticket"], "ticket")
        return finish(path, worker, message, provider)
    exact(message, "schema action cut intent provider", "wire")
    require(message["provider"] == provider, "provider", "Use the operator's pinned release.")
    with transaction(path, write=True) as db:
        return pull(db, worker, message, provider)


def review_job(db, cut, job, audit, selector, clock):
    number = job["number"]
    record = dict(number=number, target=job["gid"], state=job["state"], attempts=job["tries"],
                  leads=[], audit="pending")
    if job["state"] == "leased" and job["expires"] <= clock:
        record["state"] = "expired"
    if job["state"] != "returned":
        return record
    target, versions = fragment(db, cut, number)
    row = one(db, "SELECT * FROM attempts WHERE ticket=?", job["ticket"])
    result = decode(row["result"], "attempt")
    digest = check_hits(target, result)
    require(row["cut"] == cut and row["number"] == number and row["generation"] == job["tries"]
            and row["receipt"] == key([WIRE, row["worker"], cut, row["intent"], row["ticket"], digest]),
            "attempt", "Quarantine the inconsistent local record and recover the original owner log.")
    record.update(receipt=row["receipt"], audit="unchecked")
    if audit:
        expected = search(target)
        record["audit"] = "matched" if expected == result else "missing-hits"
    for hit in result:
        version = versions[hit["position"]]
        if selector is None or version == selector:
            record["leads"].append(dict(version=version, arguments=hit["arguments"], renames=hit["renames"]))
    return record


def inspect(path, cut, *, start=0, limit=16, supplier=None, audit=False, revision=None):
    """Return one finite owner-only slice. Reconstruct navigation without multiplying premises by hits."""
    plan.positive(limit, 64, "limit")
    plan.positive(start + 1, plan.MAX_JOBS + 1, "start")
    with transaction(path) as db:
        head = current(db)
        require(cut == head["cut"] and (revision is None or revision == head["changed"]), "revision",
                "Restart pagination at the current cut. Never combine pages across changed assignments.")
        snapshot = original(db, cut)
        info = one(db, "SELECT parent,projection,wake FROM cuts WHERE cut=?", cut)
        projection = decode(info["projection"], "plan")
        status = summary(db)
        clock = int(time.time())
        require(clock >= head["clock"], "clock", "Reconcile the controller clock before interpreting lease state.")
        counts = {row[0]: row[1] for row in db.execute(
            """SELECT CASE WHEN state='leased' AND expires<=? THEN 'expired' ELSE state END, count(*)
            FROM jobs WHERE cut=? GROUP BY 1""", (clock, cut))}
        if supplier is None:
            jobs = db.execute("SELECT * FROM jobs WHERE cut=? AND number>=? ORDER BY number LIMIT ?",
                              (cut, start, limit + 1)).fetchall()
        else:
            pin(supplier, "supplier")
            jobs = db.execute("""SELECT * FROM jobs WHERE cut=? AND number>=? AND page=
                              (SELECT page FROM suppliers WHERE cut=? AND version=?) ORDER BY number LIMIT ?""",
                              (cut, start, cut, supplier, limit + 1)).fetchall()
        # Keep recomputation outside the write path. The returned revision identifies this exact observation.
        rows = [review_job(db, cut, job, audit, supplier, clock) for job in jobs[:limit]]
        selected = {item["version"] for row in rows for item in row["leads"]}
        sources = {s["version"]: s for s in snapshot["library"] if s["version"] in selected}
        return dict(status, parent=info["parent"], observed=clock, states=counts, plan=projection,
                    wake=decode(info["wake"], "wake"), rows=rows, sources=sources, supplier=supplier,
                    next=jobs[-1]["number"] if len(jobs) > limit else None,
                    next_check="Prove the correspondence, discharge the ordered premises and replay the receiving use.")


def history(path, cut, start=0, limit=64):
    """Include expired and superseded assignments. A historical receipt can never authorize a new use."""
    plan.positive(limit, 256, "limit")
    plan.positive(start + 1, 2**31, "start")
    with transaction(path) as db:
        head = current(db)
        parent = one(db, "SELECT parent FROM cuts WHERE cut=?", cut)
        require(parent, "cut", "Select the original manifest digest from owner history.")
        rows = db.execute("""SELECT rowid AS seq,worker,host,number,generation,intent,issued,expires,recorded,receipt
                          FROM attempts WHERE cut=? AND rowid>=? ORDER BY rowid LIMIT ?""",
                          (cut, start, limit + 1)).fetchall()
        return dict(schema=plan.SCHEMA, cut=cut, parent=parent[0], active=head["cut"] == cut,
                    revision=head["changed"], attempts=[dict(row) for row in rows[:limit]],
                    next=rows[-1]["seq"] if len(rows) > limit else None, authority="none")
