"""Synthesize and certify the best lower readout of an entire finite relation."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_io import MIB, Inputs, Refusal, Replay, decode, encode, exact, key, natural, pin, require, sha, tools
from engine_read import SKILLS, provider
from work_shape import REFS, number, numbers, sequence

SCHEMA = "nyestack.observation-envelope/1"
CONTEXT = "subject consumer purpose theory model assumptions observable units"


def propose(rows):
    """Produce an untrusted candidate. Witness indices refer to the original ordered relation."""
    classes = {}
    for i, (view, truth) in enumerate(rows):
        classes.setdefault(view, []).append((truth, i))
    rule, pairs = [], []
    for view, fiber in sorted(classes.items()):
        lo, a = min(fiber)
        hi, b = max(fiber)
        pairs.append((hi - lo, a, b))
        rule.append([view, lo])
    width, first, second = max(pairs)
    return dict(rule=rule, default=0, witness=[first, second], minimum=width)


def member(i):
    return "(.tail _ " * i + "(.head _)" + ")" * i


def term(rows, units, result, limit):
    scale = numbers(bytes.fromhex(units))
    table = sequence("(" + number(k) + "," + number(v) + ")" for k, v in rows)
    body = "".join(f"if i = {number(k)} then {number(v)} else " for k, v in result["rule"])
    body += number(result["default"])
    first, second = result["witness"]
    view, low = map(number, rows[first])
    width = number(result["minimum"])
    conclusion = ("theorem decision : possible := (best " + number(limit) + ").mpr (by decide)"
                  if result["minimum"] <= limit else
                  "theorem decision : ¬possible := fun h => (by decide : ¬ " + width + " ≤ " +
                  number(limit) + ") ((best " + number(limit) + ").mp h)")
    return ("\n".join([
        "import Envelope", "open NyeStack Observation Envelope",
        "set_option maxRecDepth 8192", "set_option maxHeartbeats 4000000",
        f"def scaleId : List Nat := {scale}", f"def relation : List Row := {table}",
        f"def estimate (i : Nat) : Nat := {body}",
        f"def verified := decoder scaleId relation {width} estimate rfl",
        f"theorem best (c : Nat) : (∃ r, Works (task scaleId relation c) r) ↔ {width} ≤ c :=",
        f"  minimum scaleId relation {view} {low} {width} {member(first)} {member(second)} estimate rfl c",
        f"def possible := ∃ r, Works (task scaleId relation {number(limit)}) r",
        conclusion, "#print axioms verified", "#print axioms best", "#print axioms decision", ""])).encode()


def receive(args):
    files = Inputs()
    pin(args.pin, "pin")
    p = decode(files.read(args.policy, MIB, "policy", args.pin), "policy")
    exact(p, "schema provider tools context direction limit relation", "policy")
    exact(p["context"], CONTEXT, "policy.context")
    for field in CONTEXT.split():
        pin(p["context"][field], "policy.context." + field)
    for field in ("provider", "relation"):
        pin(p[field], "policy." + field)
    natural(p["limit"], "policy.limit")
    require(p["schema"] == SCHEMA and p["direction"] == "lower", "policy.direction",
            "Approve this version and a lower estimate in the declared unit. Other directions need another proof.")
    require(args.trusted_local and p["tools"] == tools(args.lean, files), "tools",
            "Approve a supported local compiler and sibling checker.")
    active = provider(SKILLS)
    require(active["state"] == "available" and active["provider"] == p["provider"], "provider",
            "Use the complete approved installation.")
    rows = decode(files.read(args.relation, MIB, "relation", p["relation"]), "relation")
    require(type(rows) is list and 1 <= len(rows) <= 64, "relation",
            "Supply the complete nonempty relation of at most 64 rows. Do not truncate it.")
    for i, row in enumerate(rows):
        at = f"relation[{i}]"
        require(type(row) is list and len(row) == 2, at, "Give one view and one exact output in the same model.")
        natural(row[0], at + "[0]")
        natural(row[1], at + "[1]")
    result = propose(rows)
    raw = term(rows, p["context"]["units"], result, p["limit"])
    with TemporaryDirectory() as tmp:
        replay = Replay(Path(tmp).resolve(), args.lean)
        version = replay.version()
        for name in ("Observation", "WordTransport", "Envelope"):
            replay.check(name, files.read(REFS / (name + ".lean"), MIB, name), b"")
        expected = "".join(f"'{n}' does not depend on any axioms\n" for n in ("verified", "best", "decision"))
        replay.check("CheckEnvelope", raw, expected.encode())
    files.recheck()
    require(provider(SKILLS) == active, "provider", "Recheck after the receiver stops changing.")
    return dict(schema=SCHEMA, provider=active["provider"], policy=args.pin, relation=p["relation"],
                context=key(p["context"]), version=version, proof=sha(raw), authority="none",
                direction="lower", limit=p["limit"], status="possible" if result["minimum"] <= p["limit"]
                else "impossible", **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("policy", "relation", "lean"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--pin", required=True)
    parser.add_argument("--trusted-local", action="store_true")
    try:
        sys.stdout.buffer.write(encode(receive(parser.parse_args())) + b"\n")
        return 0
    except Refusal as exc:
        message = str(exc).replace("engine_read.py read", "engine_bounds.py")
    except (OSError, ValueError, TypeError, KeyError, RecursionError, RuntimeError):
        message = "relation: Restore the exact policy, rows and checker before replay."
    print("NYE-BOUND-01 no conclusion. " + message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
