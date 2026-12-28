"""Plan structural searches, relay bounded work and recover candidate matches under one local owner."""

import argparse
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import frontier_audit
import frontier_plan as plan
import frontier_store as store
from frontier_work import WIRE, solve
from engine_io import MIB, Refusal, decode, encode, exact, key, pin, regular, require
from engine_read import SKILLS, provider
import method_work


def installed():
    result = provider(SKILLS)
    require(result["state"] == "available", "provider",
            "Restore the complete indexed installation and run registry.py check.")
    return result["provider"]


def example(release):
    """Two disclosed development requests, a repeated slot, a rival method and a deceptive supplier."""
    profile = dict(observable=key("observation"), units=key("units"), assumptions=key("assumptions"),
                   domain=key("model"), direction="exact", error=0)
    sig = [dict(result=0, args=args) for args in ([], [], [0], [0], [0, 0], [0, 0], [0])]
    view = dict(schema=method_work.SCHEMA, provider=release, run=key("run"), consumer=key("owner"),
                purpose=key("development"), theory=key("theory"), signature=sig, previous=None,
                tools=dict(lean=key("placeholder"), leanchecker=key("placeholder-checker")))
    reader = key([view[k] for k in ("run", "consumer", "purpose", "theory")])
    x = dict(variable=0, sort=0)
    methods = [
        dict(reader=reader, body=dict(version=key(label), record=key([label, "record"]),
                                     guide="compose-guarantees", state="usable", conclusion=[4, x, x],
                                     ports=ports, profile=profile, cost=2))
        for label, ports in (("left", [[2, x], [2, x]]), ("right", [[6, x]]))
    ]
    evidence = [dict(reader=reader, body=dict(version=key(i), origin=key(["origin", i]), state="usable",
                                             goal=[2, [0]], profile=profile, answer=key(["proof", i]), earlier=[]))
                for i in ("first", "spare")]
    questions, clients = {}, []
    for subject in ("words", "arrays"):
        external = key(subject)
        questions[external] = dict(context=key("context"), answer_type=key("answer-type"),
                                   acceptance=key("acceptance"), domains=["formal models", subject])
        choice = dict(method=key("left"), pins=[key("first"), None], arguments=[], request=key([subject, "ask"]))
        clients.append(dict(external=external, goal=[4, [0], [0]], profile=profile, choices=[choice],
                            attempts=[], budget=12, deadline=50))
    view["current"] = dict(head=key("head"), acquisition=key("acquisition"), epoch=1, at=1, clients=clients,
                           gate=dict(scope=key("scope"), required=["compose-guarantees"], facts=[],
                                     task="Compare two formal routes"), evidence=evidence, methods=methods)
    library = [dict(reader=reader, version=key(label), origin=key(["source", label]), profile=profile,
                    pattern=term, premises=[[2, x]] if label == "general" else [], requires=[], state="usable")
               for label, term in (("general", [5, x, x]), ("near", [5, [0], [1]]), ("other", [3, x]),
                                   ("exact", [2, [0]]), ("fixed", [6, x]))]
    workers = {f"w{i}": dict(host=f"h{i // 2}", slots=1) for i in range(4)}
    policy = dict(workers=workers, capacity=3, per_host=2, lease_seconds=120, max_attempts=3, credits=48, chunk=1)
    return dict(schema=plan.SCHEMA, view=view, questions=questions, fixed=[6], library=library, dispatch=policy)


def emit(value):
    sys.stdout.buffer.write(encode(value) + b"\n")
    sys.stdout.buffer.flush()


def receive():
    data = sys.stdin.buffer.readline(MIB + 1)
    if not data:
        return None
    require(len(data) <= MIB and data.endswith(b"\n"), "wire", "Use one newline-terminated record up to 1 MiB.")
    msg = decode(data, "wire")
    require(type(msg) is dict, "wire", "Supply one object.")
    return msg


def request(cut, intent, release, action="pull"):
    pin(cut, "cut")
    pin(intent, "intent")
    return dict(schema=WIRE, action=action, cut=cut, intent=intent, provider=release)


def response(sent):
    reply = receive()
    require(reply and all(reply.get(k) == sent[k] for k in ("schema", "cut", "intent")), "reply",
            "Keep the approved cut and intent. Look up that intent after an interrupted exchange.")
    return reply


def step(args, release, intent):
    """Perform one step on an operator-supplied, mutually authenticated duplex channel."""
    sent = request(args.cut, intent, release)
    emit(sent)
    packet = response(sent)
    if packet.get("state") == "assigned":
        result = solve(packet)
        emit(result)
        packet = response(sent)
        require(packet.get("receipt") == key([WIRE, args.worker, args.cut, intent, result["ticket"],
                                               key(result["hits"])]), "receipt",
                "Recover the original response from the owner before assuming that the result was recorded.")
    if packet.get("state") == "recorded":
        exact(packet, "schema state cut intent receipt authority", "receipt")
        pin(packet["receipt"], "receipt")
        require(packet["authority"] == "none", "receipt", "Treat a returned lead as a proposal only.")
        print(encode(packet).decode(), file=sys.stderr, flush=True)
        return 0
    exact(packet, "schema state cut intent", "status")
    require(packet["state"] in ("busy", "expired", "empty", "incomplete", "exhausted"),
            "state", "Reconcile the intent with the owner.")
    print(encode(packet).decode(), file=sys.stderr)
    return 3


def worker(args, release):
    """A retry derives exactly the same intents. Stop on pressure instead of spinning on an empty queue."""
    plan.positive(args.count, plan.MAX_JOBS, "count")
    for index in range(args.count):
        intent = args.intent if index == 0 else key([WIRE, args.cut, args.intent, index])
        code = step(args, release, intent)
        if code:
            return code
    return 0


def parser():
    public = argparse.ArgumentParser(description=__doc__)
    actions = public.add_subparsers(dest="cmd", required=True)
    for label in ("describe", "example", "load", "inspect", "history", "view", "explain", "reconcile", "status",
                  "relay", "request", "solve", "worker"):
        sub = actions.add_parser(label)
        if label in ("load", "inspect", "history", "view", "explain", "reconcile", "status", "relay"):
            sub.add_argument("--db", type=Path, required=True)
        if label in ("inspect", "history", "view", "explain", "reconcile", "request", "worker"):
            sub.add_argument("--cut", required=True)
        if label in ("worker", "relay"):
            sub.add_argument("--worker", required=True)
        if label in ("request", "worker"):
            sub.add_argument("--intent", required=True)
        if label in ("inspect", "history"):
            sub.add_argument("--start", type=int, default=0)
            sub.add_argument("--limit", type=int, default=16)
        if label == "load":
            sub.add_argument("--input", type=Path, required=True)
            sub.add_argument("--pin", required=True)
            sub.add_argument("--expect")
        if label == "view":
            sub.add_argument("--with-parent", action="store_true")
        if label == "explain":
            sub.add_argument("--target", required=True)
            sub.add_argument("--supplier", required=True)
        if label == "inspect":
            sub.add_argument("--supplier")
            sub.add_argument("--audit", action="store_true")
            sub.add_argument("--revision", type=int)
        if label == "worker":
            sub.add_argument("--count", type=int, default=1)
        if label == "request":
            sub.add_argument("--lookup", action="store_true")
    return public


def command(args):
    release = installed()
    if args.cmd == "describe":
        return dict(schema=plan.SCHEMA, wire=WIRE, provider=release, authority="none",
                    max_bytes=plan.MAX_INPUT, max_jobs=plan.MAX_JOBS, max_sources=plan.MAX_SOURCES)
    if args.cmd == "example":
        return example(release)
    if args.cmd == "load":
        raw = regular(args.input, plan.MAX_INPUT, "input")
        return store.load(args.db, raw, args.pin, release, args.expect)
    if args.cmd == "request":
        return request(args.cut, args.intent, release, "lookup" if args.lookup else "pull")
    if args.cmd == "solve":
        return solve(receive())
    if args.cmd == "worker":
        plan.actor(args.worker, "worker")
        return worker(args, release)
    if args.cmd == "relay":
        plan.actor(args.worker, "worker")
        while (msg := receive()) is not None:
            emit(store.exchange(args.db, args.worker, msg, release))
        return 0
    if args.cmd == "reconcile":
        return frontier_audit.reconcile(args.db, args.cut, release)
    if args.cmd == "history":
        return store.history(args.db, args.cut, args.start, args.limit)
    if args.cmd == "inspect":
        return store.inspect(args.db, args.cut, start=args.start, limit=args.limit, supplier=args.supplier,
                             audit=args.audit, revision=args.revision)
    with store.transaction(args.db) as db:
        if args.cmd == "view":
            view = store.original(db, args.cut)["view"]
            if args.with_parent:
                parent = store.one(db, "SELECT parent FROM cuts WHERE cut=?", args.cut)[0]
                if parent:
                    view["previous"] = store.original(db, parent)["view"]["current"]
            return view
        if args.cmd == "explain":
            head = store.current(db)
            require(head["cut"] == args.cut and head["provider"] == release, "cut",
                    "Inspect the current request under its pinned provider.")
            spec = store.original(db, args.cut)
            info = decode(store.one(db, "SELECT projection FROM cuts WHERE cut=?", args.cut)[0], "plan")
            return dict(plan.explain(spec, info, args.target, args.supplier), cut=args.cut)
        return store.summary(db)


def main():
    args = parser().parse_args()
    try:
        value = command(args)
        if isinstance(value, int):
            return value
        emit(value)
        return 3 if args.cmd == "reconcile" and value["state"] != "reproduced" else 0
    except (OSError, ValueError, TypeError, KeyError, IndexError, RecursionError, sqlite3.Error) as exc:
        detail = "Inspect the pinned request, ledger path and current owner status."
        if args.cmd == "relay":
            detail = "Check the channel binding and reconcile the same intent with the owner."
        elif isinstance(exc, Refusal):
            detail = str(exc).replace("NYE-READ-01 no checked answer. ", "").replace(" Rerun engine_read.py read.", "")
        print(f"frontier.py {args.cmd}: NYE-FRONTIER-01 request refused. {detail} "
              "Recheck with frontier.py describe.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
