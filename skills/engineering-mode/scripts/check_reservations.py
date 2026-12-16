"""Independent finite oracle for the current, installed reservation adapter. Never load contributed code."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from threading import Barrier

ADAPTER = Path(__file__).with_name("reservations.py")
LIMIT = 18446744073709551615


def ensure(ok, where, message):
    if not ok:
        raise ValueError(f"NYE-PORT-01 {where}: {message}. Hold the adapter and repeat the boundary checks.")


def compare(batch):
    count = 0
    for free in (0, 1, 2, 3, 5, 7, 8, LIMIT - 1, LIMIT):
        for n in range(5):
            for requests in product((0, 1, 2, 3, 4, LIMIT - 1, LIMIT), repeat=n):
                total = sum(requests)
                expected = None if total > free else free - total
                result = batch(free, list(requests))
                ensure(type(result) is type(expected) and result == expected, f"free={free} requests={requests}",
                       f"expected {expected}, got {result}")
                count += 1
    for bad in (-1, False, LIMIT + 1, "2", 2.0, None, [], {}):
        for free, inputs in ((bad, []), (0, [1, bad])):
            try:
                batch(free, inputs)
            except ValueError:
                continue
            ensure(False, repr([free, inputs]), "reject invalid values, including those after an oversized request")
    ensure(batch(4096, [1] * 4096) == 0, "length", "allow the stated inclusive maximum")
    try:
        batch(4097, [1] * 4097)
    except ValueError:
        return count
    raise ValueError("NYE-PORT-01 length: enforce the batch size limit and replay the maximum plus one")


def exercise(service):
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "batch.sqlite"
        service["initialize"](db, LIMIT)
        reserve = service["reserve"]
        over = reserve(db, 0, "overflow", [LIMIT, 1])
        ensure(over["accepted"] is False and over["after"] == {"epoch": 0, "free": LIMIT},
               "overflow", "an oversized batch must leave the original balance intact")
        start = Barrier(2)

        def attempt(op):
            start.wait(timeout=10)
            try:
                return reserve(db, 0, op, [0, LIMIT - 4, 2, 2])
            except ValueError as exc:
                if "stale request" in str(exc):
                    return None
                raise

        with ThreadPoolExecutor(max_workers=2) as workers:
            replies = list(workers.map(attempt, ("east", "west")))
        wins = [result for result in replies if result]
        ensure(len(wins) == 1 and wins[0]["accepted"] is True, "race", "exactly one caller must succeed")
        winner = wins[0]
        retry = reserve(db, 0, winner["operation"], [0, LIMIT - 4, 2, 2])
        ensure(retry == {**winner, "replay": True}, "replay", "recover the prior receipt without another write")
        with closing(sqlite3.connect(db)) as audit:
            actual = audit.execute("SELECT epoch, free FROM slot").fetchall()
            journal = audit.execute("SELECT op,receipt FROM log ORDER BY rowid").fetchall()
        ensure(actual == [(1, "0")] and [op for op, _ in journal] == ["overflow", winner["operation"]]
               and json.loads(journal[-1][1])["after"] == {"epoch": 1, "free": 0},
               "database", "independent storage readback differs from the expected effects")
    return {"writers": 2, "committed": 1, "balance": 0, "retry_effects": 0, "overdraft_effects": 0}


def replay(data):
    local = ADAPTER.read_bytes()
    ensure(local == data, ADAPTER.name, "supply the exact installed adapter bytes")
    service = {"__name__": "installed_reservation_service"}
    exec(compile(local, str(ADAPTER), "exec"), service)
    return {"strength": "bounded adapter observations", "subject": sha256(local).hexdigest(),
            "runtime": [list(sys.version_info[:3]), sqlite3.sqlite_version],
            "comparisons": compare(service["batch"]), "transaction": exercise(service),
            "limits": ["finite comparisons", "one local database", "two concurrent writers", "no implementation theorem"]}


if __name__ == "__main__":
    print(json.dumps(replay(ADAPTER.read_bytes()), sort_keys=True))
