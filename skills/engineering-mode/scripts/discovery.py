"""Read a bounded JSON request. Only search, apply and replay execute approved Lean inputs."""

import argparse
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import discovery_controls
import discovery_index
import discovery_lattice
import discovery_lean
import discovery_memory
import discovery_pilot
import discovery_procedure
import discovery_render
import discovery_search as search
import discovery_study
import discovery_synthesis
import discovery_transfer
from engine_io import MIB, decode, encode, key

TOOLS = {"controls": discovery_controls, "index": discovery_index, "study": discovery_study,
         "memory": discovery_memory, "pilot": discovery_pilot, "procedure": discovery_procedure, "render": discovery_render,
         "synthesis": discovery_synthesis, "transfer": discovery_transfer}
EXAMPLES = {**{k: v.example for k, v in TOOLS.items()}, "search": search.example,
            "lattice": discovery_lattice.example, "refute": discovery_render.false_example,
            "balance": discovery_render.balance_example}


def compare_replay(q, previous, observed):
    """Validate each charge ledger. Compare all logical steps, pins and cold evidence exactly."""
    def audited(row):
        search.fields(row, "trace summary receipt grants_reuse", "observation")
        trace = row["trace"]
        search.require(row["grants_reuse"] is False and
                       encode(search.inspect(trace, q)) == encode(row["summary"]),
                       "observation", "Recover the complete original branch and charge ledger.")
        # The next cap follows from the observed cost and remaining budget.
        # Both fields were independently reconstructed before this projection.
        events = [{k: v for k, v in e.items() if k not in ("cost", "limit")} for e in trace["events"]]
        return encode(dict(trace, events=events, total_cost=None)), encode(row["receipt"])

    search.require(audited(previous) == audited(observed), "replay",
                   "Preserve the discrepancy. Recheck the environment, transitions, decisions and proof.")
    return dict(previous=key(previous), observation=observed, exact=encode(observed) == encode(previous),
                prior_cost=previous["trace"]["total_cost"], replay_cost=observed["trace"]["total_cost"],
                grants_reuse=False)


def dispatch(args, payload):
    action = args.op
    if action == "example":
        return EXAMPLES[args.name]()
    if action in TOOLS:
        return TOOLS[action].run(payload)
    if action == "plan-use":
        return discovery_transfer.plan(payload)
    if action == "apply":
        search.require(discovery_transfer.plan(payload)["approval"] == args.approved, "transfer",
                       "Review the enclosing cut before execution.")
        with discovery_lean.Environment(args.lean, args.mathlib, args.objects) as environment:
            return discovery_transfer.apply(payload, args.approved, environment)
    if action == "plan":
        return search.plan(payload)
    if action in ("inspect", "resume"):
        search.fields(payload, "request trace", action)
        search.require(args.expected == key(payload["trace"]), "trace",
                       "Supply the independent digest of the prior trace.")
        if action == "inspect":
            return search.inspect(payload["trace"], payload["request"])
        return search.resume(payload["request"], payload["trace"], args.state)
    if action == "replay":
        search.fields(payload, "request observation", action)
        previous = payload["observation"]
        search.require(args.expected == key(previous), "observation",
                       "Supply the independent digest of the complete prior result.")
        q = payload["request"]
    else:
        q = payload
    search.require(search.plan(q)["approval"] == args.approved, "approval",
                   "Review the exact executable request and solver before launch.")
    with discovery_lean.Environment(args.lean, args.mathlib, args.objects) as environment:
        observation = discovery_lean.run(q, args.approved, environment)
    if action == "replay":
        return compare_replay(q, previous, observation)
    return observation


def cli():
    p = argparse.ArgumentParser(description=__doc__)
    menu = p.add_subparsers(dest="op", required=True)
    menu.add_parser("example").add_argument("name", choices=sorted(EXAMPLES))
    for op in [*TOOLS, "plan", "plan-use"]:
        menu.add_parser(op)
    for op in ("inspect", "resume", "search", "apply", "replay"):
        cmd = menu.add_parser(op)
        if op in ("inspect", "resume", "replay"):
            cmd.add_argument("--expected", required=True, help="independently retained canonical SHA-256")
        if op == "resume":
            cmd.add_argument("--state", required=True, type=int)
        if op in ("search", "apply", "replay"):
            cmd.add_argument("--approved", required=True, help="reviewed executable plan approval")
            cmd.add_argument("--lean", type=Path, required=True)
            cmd.add_argument("--mathlib", type=Path)
            cmd.add_argument("--objects", help="independent optional object digest")
    return p.parse_args()


def main():
    args = cli()
    try:
        payload = None
        if args.op != "example":
            data = sys.stdin.buffer.read(32 * MIB + 1)
            search.require(len(data) <= 32 * MIB, "request", "Split the input at a complete independent boundary.")
            payload = decode(data, "request")
        output = encode(dispatch(args, payload))
        search.require(len(output) <= 32 * MIB, "result", "Reduce the size of the independent request.")
        sys.stdout.buffer.write(output + b"\n")
    except discovery_lean.ColdRefusal as exc:
        sys.stderr.buffer.write(encode(exc.record) + b"\n")
        return 2
    except (ValueError, OSError, EOFError, subprocess.TimeoutExpired, RecursionError) as exc:
        print(f"{args.op}: NYE-DISCOVER-01 no result. {exc} Restore the reviewed inputs and retry discovery.py.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
