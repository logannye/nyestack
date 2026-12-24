"""Check finite, externally observed comparisons. No installation, publication or policy change."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_io import MIB, Inputs, Refusal, Replay, decode, encode, exact, pin, require, sha, tools
from engine_read import SKILLS, provider
from engine_removal import removal
from engine_score import Observer, compare, distinct, pins
from work_shape import REFS

SCHEMA = "nyestack.formal-comparison/1"
MODULES = ("Observation", "Acquisition", "Slate", "Erasure", "Intervention", "Improvement")


def reconstruct(policy, logs, readbacks):
    operation = policy["operation"]
    require(operation in ("compare", "remove"), "policy.operation",
            "Approve either an ordered comparison or one matched removal.")
    obs = Observer(readbacks)
    judge = compare if operation == "compare" else removal
    result = judge(obs, policy["design"], logs)
    require(obs.position == len(obs.receipts), "observer.readbacks",
            "Reconcile every independent receipt with one scheduled execution in order.")
    header = ["import Intervention", "import Improvement", "open NyeStack Slate", "set_option maxRecDepth 8192",
              "set_option maxHeartbeats 8000000"]
    roots = ["decision", "implication"]
    if operation == "remove":
        roots += ["holdCorrect", "dropCorrect", "controlCorrect"]
    elif result["status"] == "reviewable":
        roots.append("progress")
    raw = ("\n".join(header + obs.lines + ["#print axioms " + r for r in roots]) + "\n").encode()
    expected = "".join(f"'{n}' does not depend on any axioms\n" for n in roots).encode()
    return dict(**result, records=obs.position, events=obs.events, issues=obs.failures), raw, expected


def observe(args):
    files = Inputs()
    pin(args.pin, "pin")
    pin(args.audit_pin, "audit-pin")
    p = decode(files.read(args.policy, MIB, "policy", args.pin), "policy")
    exact(p, "schema operation provider tools owner observer charter exposure tariff design", "policy")
    pins(p, "provider owner observer charter exposure tariff", "policy")
    distinct([p[k] for k in ("owner", "observer", "charter", "exposure", "tariff")], "policy")
    require(p["schema"] == SCHEMA, "policy.schema", "Require the supported frozen comparison policy.")
    active = provider(SKILLS)
    require(active["state"] == "available" and active["provider"] == p["provider"], "provider",
            "Restore the independently approved, complete verifier installation.")
    require(args.trusted_local and p["tools"] == tools(args.lean, files), "tools",
            "Use the approved local Lean distribution and sibling checker.")
    audit = decode(files.read(args.audit, MIB, "observer", args.audit_pin), "observer")
    exact(audit, "schema policy observer records readbacks", "observer")
    require(audit["schema"] == SCHEMA and audit["policy"] == args.pin and audit["observer"] == p["observer"],
            "observer", "Obtain a separate readback bound to this exact owner plan and observer.")
    pin(audit["records"], "observer.records")
    data = decode(files.read(args.records, MIB, "records", audit["records"]), "records")
    exact(data, "schema policy histories", "records")
    require(data["schema"] == SCHEMA and data["policy"] == args.pin,
            "records.policy", "Use only histories enrolled under the selected plan.")
    result, raw, expected = reconstruct(p, data["histories"], audit["readbacks"])
    with TemporaryDirectory() as tmp:
        replay = Replay(Path(tmp).resolve(), args.lean)
        version = replay.version()
        for name in MODULES:
            replay.check(name, files.read(REFS / (name + ".lean"), MIB, name), b"")
        replay.check("Qualification", raw, expected)
    files.recheck()
    require(provider(SKILLS) == active, "provider", "Reopen the comparison after the installation stabilizes.")
    return dict(schema=SCHEMA, operation=p["operation"], version=version, provider=p["provider"],
                policy=args.pin, audit=args.audit_pin, histories=audit["records"], tariff=p["tariff"],
                proof=sha(raw), authority="none", scope="conditional on independent formal readbacks", **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for flag in ("policy", "records", "audit", "lean"):
        parser.add_argument("--" + flag, type=Path, required=True)
    for flag in ("pin", "audit-pin"):
        parser.add_argument("--" + flag, required=True)
    parser.add_argument("--trusted-local", action="store_true")
    try:
        sys.stdout.buffer.write(encode(observe(parser.parse_args())) + b"\n")
        return 0
    except Refusal as exc:
        message = str(exc).replace("engine_read.py read", "engine_qualify.py")
    except (OSError, KeyError, RecursionError, RuntimeError, TypeError, ValueError):
        message = "records: Restore the complete bounded comparison and verifier before retrying."
    print("NYE-QUAL-01 no decision. " + message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
