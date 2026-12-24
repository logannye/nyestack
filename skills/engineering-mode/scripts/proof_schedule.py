"""Check an advisory work list on one preauthorized immutable view. No execution or admission."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_io import MIB, Refusal, Replay, decode, encode, exact, key, natural, pin, tools
from method_work import charges
from proof_catalog import Library
from work_shape import array

SCHEMA = "nyestack.schedule/1"
SCOPE = ("Conditional queue projection only. The view owner attests completeness, current permissions, "
         "live support, call determinism and prices. No answer, budget reservation, permission or action.")


def check(test, at, repair):
    if not test:
        raise ValueError(f"{at}: NYE-PLAN-01 schedule held. {repair} Recheck the pinned view with proof_schedule.py.")


def names(values, at):
    for i, name in enumerate(array(values, 8, at)):
        pin(name, f"{at}[{i}]")
    return tuple(values)


def identity(obj, at, fields, vector):
    exact(obj, fields + " " + vector, at)
    for field in fields.split():
        pin(obj[field], at + "." + field)
    return tuple(obj[k] for k in fields.split()) + names(obj[vector], at + "." + vector)


def call(obj, at):
    return identity(obj, at, "library profile procedure", "arguments")


def row(obj, at):
    return identity(obj, at, "version statement term", "earlier")


def distinct(values, at, parse, limit):
    result = {}
    for i, v in enumerate(array(values, limit, at)):
        name = parse(v, f"{at}[{i}]")
        check(name not in result, f"{at}[{i}]", "Retain each complete identity once.")
        result[name] = i
    return list(result)


def observations(frame):
    exact(frame, "schema head policy reader tariff grants live notes attempts order overhead cap", "frame")
    check(frame["schema"] == SCHEMA, "schema", "Use the supported single-view format.")
    for k in ("head", "policy", "reader", "tariff"):
        pin(frame[k], k)
    for k in ("overhead", "cap"):
        natural(frame[k], k)
    grants = distinct(frame["grants"], "grants", call, 16)
    live = distinct(frame["live"], "live", row, 32)
    notes = {}
    for i, note in enumerate(array(frame["notes"], 16, "notes")):
        at = f"notes[{i}]"
        exact(note, "call rows", at)
        k = call(note["call"], at + ".call")
        check(k not in notes, at, "Use one complete response per deterministic call, including a known miss.")
        notes[k] = [row(v, f"{at}.rows[{j}]") for j, v in enumerate(array(note["rows"], 8, at + ".rows"))]
    # Missing or untrustworthy observations have no note. Never infer completion from their absence.
    versions = {}
    for item in live + [v for vs in notes.values() for v in vs]:
        check(versions.setdefault(item[0], item) == item, "live/notes.rows",
              "Use a new version when the statement, term or ordered local dependencies change.")
    return grants, live, notes


def attempts(frame):
    spent = charges(frame, "attempts")
    known = {item["id"] for item in frame["attempts"]}
    calls, fees = [], []
    for i, item in enumerate(array(frame["order"], 16, "order")):
        at = f"order[{i}]"
        exact(item, "id call cost", at)
        pin(item["id"], at + ".id")
        check(item["id"] not in known, at + ".id", "Charge each new attempt under its own fresh identity.")
        known.add(item["id"])
        calls.append(call(item["call"], at + ".call"))
        natural(item["cost"], at + ".cost")
        fees.append(item["cost"])
    return calls, fees, spent


def project(frame):
    grants, live, notes = observations(frame)
    calls, fees, spent = attempts(frame)
    keep = [i for i, c in enumerate(calls) if c not in grants or c not in notes
            or any(t not in live for t in notes[c])]
    overhead = frame["overhead"]
    total = spent + overhead + sum(fees[i] for i in keep)
    result = dict(positions=keep, first=keep[0] if keep else None, spent=spent, overhead=overhead,
                  quoted=total, fits=total <= frame["cap"])
    return result, (grants, live, notes, calls, fees)


def certificate(frame, model, result):
    """Emit only locally enumerated names, validated naturals and fixed syntax."""
    grants, live, notes, calls, fees = model
    atoms = {}

    def text(xs):
        return "[" + ",".join(xs) + "]"

    def ids(v):
        return str([atoms.setdefault(s, len(atoms)) for s in v])

    def rows(xs):
        return text(map(ids, xs))

    def cases(values, default):
        return "".join(f"if i = {i} then {v} else " for i, v in enumerate(values)) + default

    answers = text(f"({ids(k)},{rows(vs)})" for k, vs in notes.items())
    # Keep the term depth logarithmic even for a full ledger.
    charges_at_cut = [str(v["cost"]) for v in frame["attempts"]] or ["0"]
    while len(charges_at_cut) > 1:
        charges_at_cut = ["(" + "+".join(charges_at_cut[i:i + 2]) + ")"
                          for i in range(0, len(charges_at_cut), 2)]
    index = "i" if calls else "_"
    order = list(range(len(calls)))
    positions = result["positions"]
    amount = result["quoted"]
    cap = frame["cap"]
    fit = str(result["fits"]).lower()
    src = [
        "import Schedule", "namespace ForecastReceipt", "open NyeStack.Schedule NyeStack.Restart",
        f"def view : Snapshot := ⟨{rows(grants)},{rows(live)},{answers}⟩",
        f"def query ({index} : Nat) : NameList := {cases(map(ids, calls), '[]')}",
        f"def price ({index} : Nat) : Nat := {cases(fees, '0')}",
        f"def previous : Nat := {charges_at_cut[0]}",
        f"def spent : Nat := previous + {frame['overhead']}",
    ]
    tests = {
        "charges": f"previous = {result['spent']} := rfl",
        "plan": f"kept view query {order} = {positions} := rfl",
        "cost": f"quote price spent {positions} = {amount} := rfl",
        "budget": f"decide (quote price spent {positions} ≤ {cap}) = {fit} := rfl",
        "initial": f"({positions} : List Nat).head? = "
                   + ("none" if result["first"] is None else f"some {result['first']}") + " := rfl",
        "rows": "(work : NameList → List NameList) (h : Sound (pageFor view) work) (r : NameList) : "
                f"Ready (fun x => x ∈ view.live) (fun i => work (query i)) {order} r ↔ "
                f"Ready (fun x => x ∈ view.live) (fun i => work (query i)) {positions} r := "
                f"soundPlan view query work h {order} r",
        "ceiling": f"(∃ out, NyeStack.AttemptBudget.admit (NyeStack.Schedule.charges price) {cap} "
                   f"(prior spent) {positions} = some out) ↔ {amount} ≤ {cap} := "
                   f"affordable price spent {cap} {positions}",
    }
    for name, stmt in tests.items():
        src.append(f"theorem {name} " + ("" if name == "rows" else ": ") + stmt)
        src.append(f"#print axioms ForecastReceipt.{name}")
    src.append("end ForecastReceipt")
    output = "".join(f"'ForecastReceipt.{name}' does not depend on any axioms\n" for name in tests)
    return ("\n".join(src) + "\n").encode(), output.encode()


def verify(args):
    check(args.trusted_local, "trust", "Review the installation and toolchain before running local Lean.")
    pin(args.pin, "pin")
    lib = Library()
    check(args.provider_pin == lib.release, "provider-pin", "Use the separately approved installation.")
    digests = tools(args.lean, lib.files)
    check(args.tool_pin == key(digests), "tool-pin", "Use the two approved verifier binaries.")
    frame = decode(lib.files.read(args.frame, MIB, "frame", args.pin), "frame")
    result, model = project(frame)
    src, logs = certificate(frame, model, result)
    sources, paths = lib.inventory(lib.select(["schedule"]))
    with TemporaryDirectory() as tmp:
        kernel = Replay(Path(tmp).resolve(), args.lean)
        version = kernel.version()
        inputs = {paths[name]: kernel.check(name, data, b"") for name, data in sources.items()}
        checked = kernel.check("ForecastReceipt", src, logs)
    lib.recheck()
    record = dict(schema=SCHEMA, state="advisory", input=args.pin, provider=lib.release, lean=version,
                  tools=digests, sources=inputs, check=checked, scope=SCOPE, **result)
    return dict(**record, receipt=key(record))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--frame", required=True, type=Path)
    cli.add_argument("--lean", required=True, type=Path)
    for name in ("pin", "provider-pin", "tool-pin"):
        cli.add_argument("--" + name, required=True)
    cli.add_argument("--trusted-local", action="store_true")
    args = cli.parse_args()
    try:
        output = verify(args)
    except Refusal as e:
        repair = str(e).split("no checked answer. ")[-1].removesuffix(" Rerun engine_read.py read.")
        cli.exit(1, f"{e.field}: NYE-PLAN-01 schedule held. {repair} Recheck the view with proof_schedule.py.\n")
    except ValueError as e:
        cli.exit(1, f"{e}\n")
    except OSError:
        cli.exit(1, "workspace: NYE-PLAN-01 schedule held. Check temporary storage and rerun proof_schedule.py.\n")
    print(encode(output).decode())


if __name__ == "__main__":
    main()
