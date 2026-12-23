"""Independent readback and bounded comparison for the public recipient."""

from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sqlite3
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
KEY = [1, 2, 3, 4, 5]
FIRST, SECOND, THIRD = [1, 6, 1], [2, 7, 2], [3, 6, 3]
DATA = "010203040506"
REPLIES = ("denied", "stale", "malformed", "assigned", "revoked", "missing", "conflict",
           "unresolved", "stored", "known")
EMIT = """import AdapterCases
def main : IO Unit := do
  for (ids,steps) in NyeStack.AdapterCases.vectors do
    IO.println (toString ([ids] :: steps))
"""


def need(ok, where, remedy):
    if not ok:
        raise ValueError(f"{where}: NYE-A2-04 transition evidence invalid. {remedy} Rerun observe.py.")


def grab(db, job=5):
    """Read all four projections independently, in the same snapshot."""
    with closing(sqlite3.connect(Path(db).resolve().as_uri() + "?mode=ro", uri=True)) as con:
        con.execute("BEGIN")
        header = list(con.execute(
            "SELECT principal,tenant,resource,action,job,clock,generation,worker,attempt,active,"
            "expires FROM jobs WHERE job=?", (job,)).fetchone())
        payload = con.execute("SELECT width,data FROM payloads WHERE job=?", (job,)).fetchone()
        effect = con.execute(
            "SELECT generation,worker,attempt,tick,amount FROM effects WHERE job=?", (job,)).fetchone()
        parts = [[i, *part] for i, part in con.execute(
            "SELECT ordinal,part FROM records WHERE job=? ORDER BY ordinal", (job,))]
        blob = [] if payload is None else [payload[0], *payload[1]]
        stamp = [] if effect is None else [*header[:5], *effect, *blob]
        return [header, blob, stamp, *parts]


def response(answer):
    code = REPLIES.index(answer["reply"])
    if code < 8:
        need(set(answer) == {"reply"}, "reply", "Remove data on an unsuccessful response.")
        return [code]
    r = answer["receipt"]
    need(set(answer) == {"reply", "receipt"} and
         set(r) == {"key", "writer", "tick", "count", "width", "data"}, "receipt",
         "Restore all and only the versioned receipt fields.")
    return [code, *r["key"], *r["writer"], r["tick"], r["count"], r["width"],
            *bytes.fromhex(r["data"])]


def assign(tick, writer, expires):
    return dict(key=KEY, tick=tick, op="assign", writer=writer, expires=expires)


def submit(tick, writer, data=DATA, width=2):
    return dict(key=KEY, tick=tick, op="submit", writer=writer, width=width, data=data)


def status(tick, data=DATA):
    return dict(key=KEY, tick=tick, op="status", width=2, data=data)


def crossed(request, index):
    key = KEY.copy()
    key[index] = 9
    return dict(request, key=key)


def alphabet():
    return [
        assign(1, FIRST, 12), assign(2, SECOND, 12), submit(3, FIRST), submit(3, SECOND),
        dict(key=KEY, tick=3, op="revoke", generation=1),
        dict(key=KEY, tick=3, op="revoke", generation=2),
        status(3), submit(12, SECOND), status(18), status(19),
        submit(4, SECOND, width=3), submit(4, SECOND, "0304"),
        submit(4, SECOND, "010203040506070809", 4), submit(3, SECOND, ""),
        submit(3, FIRST, "", 0), submit(19, FIRST), assign(5, THIRD, 30), submit(5, THIRD),
        submit(4, [2, 8, 2]), submit(4, [2, 7, 1]), crossed(submit(4, SECOND), 1),
        crossed(submit(4, SECOND), 0), crossed(status(4), 2), crossed(submit(4, SECOND), 3),
        crossed(status(4), 4), submit(11, SECOND), assign(11, THIRD, 11), status(4, "03")
    ]


def histories():
    prefixes = [[], [0], [0, 1], [0, 4], [0, 1, 5], [0, 2], [0, 1, 3], [0, 1, 3, 16],
                [0, 1, 16], [0, 1, 3, 19], [0, 1, 13], [0, 1, 9], [0, 1, 3, 9], [0, 1, 16, 17]]
    return [pre + [i] for pre in prefixes for i in range(28)]


def encode(record):
    return json.dumps(record, separators=(",", ":")).encode()


def pins(records):
    ids = histories()
    need(len(records) == len(ids) == 392, "AdapterCases", "Reconcile the full history list.")
    receipt = {}
    for expected, line in zip(ids, records):
        need(line[0] == [expected] and len(line) == len(expected) + 1, expected,
             "Restore the corresponding serialized history and all intermediate observations.")
        receipt[".".join(map(str, expected))] = sha256(encode(line)).hexdigest()
    need(len(receipt) == 392, "AdapterCases", "Remove repeated histories.")
    return receipt


def compare(live=None):
    expected = json.loads((HERE / "observations.json").read_bytes())
    if live is not None:
        need(pins(live) == expected, "observations.json", "Reconcile with a fresh Lean emission.")
    api = run_path(str(HERE / "recipient.py"))
    calls, log, seen = alphabet(), [], Counter()
    for i, ids in enumerate(histories()):
        entry = [[ids]]
        with TemporaryDirectory(prefix="job-") as temp:
            db = Path(temp) / "store.db"
            api["initialize"](db, [KEY])
            for tick, action in enumerate(ids, start=1):
                answer = api["call"](db, calls[action])
                seen[answer["reply"]] += 1
                step = [response(answer), *grab(db)]
                if live is not None:
                    need(encode(step) == encode(live[i][tick]), f"history {ids} step {tick}",
                         f"Inspect actual {step!r} against model {live[i][tick]!r}.")
                entry.append(step)
        key = ".".join(map(str, ids))
        need(sha256(encode(entry)).hexdigest() == expected.get(key), key,
             "Compare this history with check.py and repair the first divergent step.")
        log.append(entry)
    need(pins(log) == expected and set(seen) == set(REPLIES), "observations.json",
         "Reconcile extra, absent or uncovered outcomes.")
    return dict(histories=len(log), transitions=sum(seen.values()), replies=dict(seen),
                trace_sha256=sha256(encode(log)).hexdigest(), sqlite=sqlite3.sqlite_version)


if __name__ == "__main__":
    print(json.dumps(compare(), sort_keys=True))
