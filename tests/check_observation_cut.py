"""Check a late event, interrupted update, competing cuts, wrong scope and corrupt cache."""

import argparse
from contextlib import closing
from copy import deepcopy
from itertools import product
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))

import engine_checkpoint as client  # noqa: E402
from engine_cut import CONTEXT, SCHEMA, Export, REFS, SKILLS, fields, materialize, provider  # noqa: E402
from engine_io import Inputs, Refusal, Replay, encode, key, sha, tools  # noqa: E402

MAX = 2**63 - 1


def check(ok, field):
    if not ok:
        raise ValueError(f"{field}: expected checkpoint outcome missing. Confirm the approved prefix and replay.")


def fixture(store, lean):
    journal = dict(schema=SCHEMA, rows=[
        dict(id=key("unrelated"), updates=[]),
        dict(id=key("two events"), updates=[[1, 2, 0, 0], [1, 1, 1, 7]]),
        dict(id=key("new key"), updates=[[MAX, MAX, 1, 0], [1, 3, 1, MAX], [1, 3, 1, MAX]])])
    policy = dict(schema=SCHEMA, allow=True, context={f: key(f) for f in CONTEXT}, lease=key("fresh"),
                  store=key(str(store)), provider=provider(SKILLS)["provider"], tools=tools(lean, Inputs()), epoch=1,
                  parent=None, expires=int(time.time()) + 1800, applied=1, journal=key(journal))
    return journal, policy


def request(store, lean, journal, policy, action="apply"):
    for name, data in [("journal", journal), ("policy", policy)]:
        (store.parent / name).write_bytes(encode(data))
    return SimpleNamespace(action=action, store=store, lean=lean, trusted_local=True, lease=policy["lease"],
                           policy=store.parent/"policy", pin=sha(encode(policy)), journal=store.parent/"journal")


def public(a, field=None):
    args = [sys.executable, "-IB", client.__file__, a.action, "--store", a.store, "--policy", a.policy, "--pin", a.pin,
            "--journal", a.journal, "--lease", a.lease, "--trusted-local", "--lean", a.lean]
    p = subprocess.run(args, capture_output=True, cwd=a.store.parent, timeout=480)
    if field:
        check(p.returncode == 2 and not p.stdout and (field + ": NYE-READ-01").encode() in p.stderr,
              f"expected rejection at {field}, received {p.stderr[:320]!r}")
        return
    check(not p.returncode and not p.stderr, f"public entry {p.stderr[:420]!r}")
    result = json.loads(p.stdout)
    check(result["authority"] == "none", "scope")
    return result


def cells(store):
    with closing(sqlite3.connect(store.as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute("SELECT k,revision,value FROM cells ORDER BY k").fetchall()


def refuses(f, field):
    try:
        f()
    except Refusal as exc:
        check(exc.field == field, f"expected {field}, saw {exc.field}")
        return
    check(False, field)


def finite(lean):
    # Vary all eight decisions independently in the normalized Lean predicate.
    lines = ["import CutWire", "open NyeStack.Retained"]
    for flags in product((False, True), repeat=8):
        parent, prefix, scope, epoch, active, height, start, end = flags
        old = (1, 1, 3, 2, 2, 4)
        fresh = (int(scope), 1 + int(epoch), 7, 2 if height else 1, 3 if start else 1, 8)
        step = (3 if parent else 9, 4 if prefix else 6, fresh, 4 if end else 0, 1 + int(active))
        expected = "true" if all(flags) else "false"
        lines.append(f"example : accepts {fields(old)} {fields(step)} 1 = {expected} := rfl")
    # Cold maxima computed without the production fold. Resume SQL at each possible cut.
    alphabet = [(1, 1, 2), (1, 2, None), (1, 3, 0), (0, 1, None), (0, 3, 8)]
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        db.execute(client.TABLES["cells"])
        for i, tape in enumerate(product(alphabet, repeat=3)):
            def cold(events):
                return [max(e for e in events if e[0] == k) for k in sorted({e[0] for e in events})]

            expected = cold(tape)
            lines += materialize("tape" + str(i), tape, expected)
            for n in range(4):
                db.execute("DELETE FROM cells")
                db.executemany("INSERT INTO cells VALUES (?,?,?)", cold(tape[:n]))
                db.executemany(client.UPSERT, tape[n:])
                check(db.execute("SELECT * FROM cells ORDER BY k").fetchall() == expected, f"cut {i}/{n}")
    with TemporaryDirectory() as tmp:
        replay = Replay(Path(tmp).resolve(), lean)
        for name in ("Retained", "CutWire"):
            replay.check(name, (REFS / (name + ".lean")).read_bytes(), b"")
        replay.check("CrossCheck", ("\n".join(lines) + "\n").encode(), b"")


def verify(lean):
    os.umask(0o077)
    with TemporaryDirectory() as tmp:
        store = Path(tmp).resolve() / "observations.sqlite"
        journal, p = fixture(store, lean)

        def req(policy, obj=journal, action="apply"):
            return request(store, lean, obj, policy, action)

        first = public(req(p))
        original = [(1, 2, None)]
        check(first["visible"] == key([]) and cells(store) == original, "deletion retained")
        receipt = first["checkpoint"]
        check(first["status"] == "advance" and receipt["applied"] == 1, "initial")
        print("checkpoint with one retained deletion", flush=True)
        successor = dict(p, epoch=2, parent=receipt["token"], lease=key("next"), applied=3)
        sibling = deepcopy(journal)
        sibling["rows"][1]["updates"][1][3] = 8
        public(req(dict(successor, journal=key(sibling)), sibling), "store.prefix")
        public(req(dict(successor, epoch=1)), "parent")
        public(req(dict(successor, parent=key("fork"))), "parent")
        public(req(dict(successor, expires=0)), "expires")
        public(req(dict(successor, applied=0)), "applied")
        public(req(dict(successor, applied=6)), "applied")
        public(req(dict(successor, context=dict(p["context"], observable=key("changed")))), "store.prefix")
        a = req(successor)
        a.lease = p["lease"]
        public(a, "lease")
        for n, bad in enumerate(([1, 2, 1, 4], [2, 0, 1, 4], [0, 1, 0, 1], [1, 4, 2, 3],
                                 [True, 1, 1, 0], [1, MAX+1, 1, 0])):
            wrong = deepcopy(journal)
            wrong["rows"][-1]["updates"].append(bad)
            field = "journal.rows[2].updates[3]" + {4: "[0]", 5: "[1]"}.get(n, "")
            public(req(dict(successor, journal=key(wrong)), wrong), field)
        check(cells(store) == original, "holds changed state")
        # A transaction loses its process after updating a cell and before writing the new cut.
        cmd = """import sqlite3,os,sys
db=sqlite3.connect(sys.argv[1])
db.execute("BEGIN IMMEDIATE")
db.execute("UPDATE cells SET revision=9,value=999")
os._exit(19)
"""
        process = subprocess.run([sys.executable, "-IB", "-c", cmd, store], capture_output=True, timeout=30)
        check(process.returncode == 19 and cells(store) == original, "interruption")
        a = req(successor)
        worker = Export(a)
        old, _ = client.prepare(a, worker)
        correct = client.UPSERT
        try:
            client.UPSERT = "INSERT OR REPLACE INTO cells VALUES (?,?,?)"

            def corrupt():
                with client.transaction(store, True) as db:
                    client.apply(db, worker, old, "apply")

            refuses(corrupt, "store.cells")
        finally:
            client.UPSERT = correct
        check(cells(store) == original, "late update regression")
        second = public(req(successor))
        check(cells(store) == [*original, (MAX, MAX, 0)] and second["visible"] == key([(MAX, MAX, 0)]),
              "new key, delayed older value")
        renewed = dict(successor, parent=second["checkpoint"]["token"], epoch=3, applied=5, lease=p["lease"])
        final = public(req(renewed))
        check(cells(store) == [(1, 3, MAX), (MAX, MAX, 0)], "cold read")
        check(public(req(renewed))["status"] == "known", "lost reply")
        check(public(req(renewed, action="verify"))["checkpoint"] == final["checkpoint"], "fresh verification")
        public(req(p), "parent")
        with client.transaction(store, True) as db:
            refuses(lambda: client.apply(db, worker, old, "apply"), "parent")
        extension = deepcopy(journal)
        extension["rows"] += [dict(id=key("empty"), updates=[]),
                              dict(id=key("extension"), updates=[[1, 4, 0, 0], [0, 1, 1, 5]])]
        latest = dict(renewed, epoch=4, parent=final["checkpoint"]["token"], journal=key(extension), applied=7)
        for field in ("model", "assumptions", "units"):
            changed = dict(latest, context={**p["context"], field: key("another")})
            public(req(changed, extension), "store.prefix")
        # The grant can expire after an expensive proof and before commit.
        draft = Export(req(latest, extension))

        def expire():
            with client.transaction(store, True) as db, patch.object(client, "instant", lambda: latest["expires"]):
                client.apply(db, draft, final["checkpoint"], "apply")

        refuses(expire, "expires")
        check(cells(store) == [(1, 3, MAX), (MAX, MAX, 0)], "expiry at commit")
        appended = public(req(latest, extension))
        check(appended["checkpoint"]["height"] == 5 and appended["checkpoint"]["applied"] == 7 and
              cells(store) == [(0, 1, 5), (1, 4, None), (MAX, MAX, 0)], "append past an empty row")
        public(req(renewed, action="verify"), "store.height")
        with closing(sqlite3.connect(store, isolation_level=None)) as db:
            db.execute("DELETE FROM cells WHERE k=1")
            public(req(latest, extension, "verify"), "store.cells")
            db.execute("CREATE TABLE incoming(k INTEGER)")
            public(req(latest, extension, "verify"), "store.schema")
    finite(lean)
    print(json.dumps(dict(cuts=4, delayed=1, interrupted=1, rejected_updates=17, duplicate=1,
                          late_worker=1, bad_writer=1, changed_schema=1, removed_cell=1, expiry=1,
                          old_export=1, guard_cases=256, sql_cuts=500, lean_tapes=125)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lean", type=Path, required=True)
    verify(parser.parse_args().lean)
