"""A bounded owner-approved export of normalized rows. Never open an Engine database."""

from pathlib import Path
from tempfile import TemporaryDirectory

from engine_io import Inputs, MIB, Replay, decode, exact, key, natural, pin, require, sha, tools
from engine_read import SKILLS, provider
from work_shape import REFS, number, numbers

SCHEMA = "nyestack.observation-checkpoint/1"
CONTEXT = ("subject", "consumer", "purpose", "run", "theory", "model", "observable", "units", "assumptions")
EVENTS = 128
ROWS = 64


def unpack(data):
    exact(data, "schema rows", "journal")
    require(data["schema"] == SCHEMA and type(data["rows"]) is list and len(data["rows"]) <= ROWS,
            "journal.rows", "Supply at most 64 authenticated rows of this version.")
    versions, events, ids = {}, [], set()
    for i, row in enumerate(data["rows"]):
        field = f"journal.rows[{i}]"
        exact(row, "id updates", field)
        pin(row["id"], field + ".id")
        require(row["id"] not in ids, field, "Keep a distinct local identity for every acquisition.")
        ids.add(row["id"])
        require(type(row["updates"]) is list and len(events) + len(row["updates"]) <= EVENTS, field,
                "Use a complete bounded export of at most 128 ordered events.")
        for j, wire in enumerate(row["updates"]):
            at = f"{field}.updates[{j}]"
            require(type(wire) is list and len(wire) == 4, at, "Give key, revision, tag and payload.")
            for pos, x in enumerate(wire):
                natural(x, f"{at}[{pos}]")
            k, rev, tag, n = wire
            require(rev and tag in (0, 1) and (tag or n == 0), at,
                    "Use positive revisions, tag 1 for a value or [0,0] for a deletion.")
            value = n if tag else None
            require(versions.setdefault((k, rev), value) == value, at,
                    "Two payloads claim one key and revision. Reconcile the upstream catalog.")
            events.append((k, rev, value))
    return data["rows"], events


def cold(events):
    """Pick maxima from the complete tape, independently of the incremental SQL."""
    maxima = {}
    for k, rev, value in events:
        maxima.setdefault(k, {})[rev] = value
    return [(k, max(d), d[max(d)]) for k, d in sorted(maxima.items())]


def marker(scope, epoch, rows, applied, policy, cells):
    record = dict(scope=scope, epoch=epoch, height=len(rows), prefix=key(rows), applied=applied,
                  policy=policy, materialized=key(cells))
    return dict(**record, token=key(record))


def cell(rev, value):
    literal = "none" if value is None else "some " + number(value)
    return f"({number(rev)},{literal})"


def event(k, rev, value):
    return "⟨" + number(k) + "," + cell(rev, value)[1:-1] + "⟩"


def materialize(name, events, cells):
    values = ",".join(event(*v) for v in events)
    lines = [f"def {name} : List Event := [{values}]"]
    for k, rev, value in cells:
        lines.append(f"example : lookupAt {number(k)} {name} = {cell(rev, value)} := rfl")
    return lines


def certificate(part, events, before, after, vector, rows):
    lines = ["import CutWire", "open NyeStack.Retained", "set_option maxRecDepth 8192",
             "set_option maxHeartbeats 2500000"]
    wires = [v for r in rows for v in r["updates"]]
    for raw, e in zip(wires, events, strict=True):
        wire = "(" + numbers(raw)[1:-1] + ")"
        lines.append(f"example : unpack {wire} = some {event(*e)} := rfl")
    lines += materialize("saved", events[:part], before)
    lines += materialize("delta", events[part:vector["end"]], [])
    old = {k: (rev, value) for k, rev, value in before}
    for k, rev, value in after:
        init = cell(*old.get(k, (0, None)))
        v = cell(rev, value)
        kk = number(k)
        lines += [f"example : delta.foldl (select {kk}) {init} = {v} := rfl",
                  f"example : lookupAt {kk} (saved ++ delta) = {v} := rfl"]
    if "guard" in vector:
        head, step, time = vector["guard"]
        lines.append(f"example : accepts {head} {step} {number(time)} = true := rfl")
    return ("\n".join(lines) + "\n").encode()


def fields(values):
    return "⟨" + ",".join(fields(v) if type(v) is tuple else number(v) for v in values) + "⟩"


def guard(old, proposal, policy, rows, events, time):
    """Intern fixed digest identifiers by equality. No text fields enter the Lean source."""
    codes = {}

    def ident(value):
        return codes.setdefault(value, len(codes))

    def head(m):
        return ident(m["scope"]), m["epoch"], ident(m["token"]), m["height"], m["applied"], ident(m["prefix"])

    expected = key(rows[:old["height"]])
    prev = head(old)
    step = ident(policy["parent"]), ident(expected), head(proposal), len(events), policy["expires"]
    return fields(prev), fields(step), time


class Export:
    def __init__(self, args):
        self.files = files = Inputs()
        pin(args.pin, "pin")
        p = self.policy = decode(files.read(args.policy, MIB, "policy", args.pin), "policy")
        exact(p, "schema provider tools store context lease parent epoch expires journal applied allow", "policy")
        require(p["schema"] == SCHEMA and p["allow"] is True and args.trusted_local, "policy",
                "Require this exact approved normalized export and trusted local tools.")
        for f in ("provider", "lease", "store", "journal"):
            pin(p[f], "policy." + f)
        exact(p["context"], " ".join(CONTEXT), "policy.context")
        for f in CONTEXT:
            pin(p["context"][f], "policy.context." + f)
        for f in ("epoch", "expires", "applied"):
            natural(p[f], "policy." + f)
        if p["parent"] is not None:
            pin(p["parent"], "policy.parent")
        require(p["epoch"] and p["lease"] == args.lease, "lease", "Refresh the positive grant epoch and exact lease.")
        require(p["store"] == key(str(args.store)), "store", "Select the independently approved absolute cache path.")
        self.status = provider(SKILLS)
        require(self.status["state"] == "available" and self.status["provider"] == p["provider"], "provider",
                "Restore the authorized version of all receiver resources.")
        require(p["tools"] == tools(args.lean, files), "tools", "Use the pinned compiler and kernel checker.")
        self.lean = args.lean
        self.rows, self.events = unpack(decode(files.read(args.journal, MIB, "journal", p["journal"]), "journal"))
        require(p["applied"] <= len(self.events), "applied", "Use an event cut within the approved journal.")
        self.cells = cold(self.events[:p["applied"]])
        scope = key([p["store"], p["context"], p["provider"]])
        self.head = marker(scope, p["epoch"], self.rows, p["applied"], args.pin, self.cells)

    def recheck(self, now):
        self.files.recheck()
        require(provider(SKILLS) == self.status, "provider", "Use the same resources throughout the transaction.")
        require(now() < self.policy["expires"], "expires", "Obtain a current approved lease and parent token.")

    def check(self, old, before, time):
        plan = dict(end=self.head["applied"])
        n = 0
        if old is not None:
            n = old["applied"]
            if old != self.head:
                plan["guard"] = guard(old, self.head, self.policy, self.rows, self.events, time)
        raw = certificate(n, self.events, before, self.cells, plan, self.rows)
        with TemporaryDirectory() as tmp:
            replay = Replay(Path(tmp).resolve(), self.lean)
            version = replay.version()
            for name in ("Retained", "CutWire"):
                replay.check(name, self.files.read(REFS / (name + ".lean"), MIB, name), b"")
            replay.check("CompareCut", raw, b"")
        return dict(version=version, proof=sha(raw), instant=time)
