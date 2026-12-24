"""Replay scoped proof transfers and check the externally visible schedule against fixed examples."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS.resolve()))

from engine_io import Inputs, Refusal, Replay, encode, key, sha, tools  # noqa: E402
from proof_catalog import references  # noqa: E402
from proof_schedule import certificate, project  # noqa: E402

OWNERS = {
    "registry-split": ["reconcile-data"],
    "leaf-extension": ["analyze-minimal-counterexamples"],
    "peak": ["invent-computational-methods"],
    "volume": ["develop-mathematical-theory"],
    "distance": ["test-emergent-geometry"],
    "quadratic": ["synthesize-auxiliary-lemmas"],
    "forecast": ["measure-predictive-complexity"],
    "pruning": ["verify-incremental-computation"],
    "attempts": ["run-experiment-campaigns"],
    "response": ["validate-observation-models"],
    "distinguishing-counts": ["measure-predictive-complexity", "validate-observation-models"],
    "shared-error": ["test-measurement-consistency"],
    "deadline": ["test-simulation-fidelity"],
    "correction": ["validate-benchmarks"],
    "unit-weights": ["analyze-research-evidence"],
    "schedule": ["verify-incremental-computation", "run-experiment-campaigns"],
}


def check(ok, location):
    if not ok:
        raise ValueError(f"{location}: transfer failed. Restore the reviewed fixture and rerun check_transfer.py.")


def read(script, *args, reject=None):
    p = subprocess.run([sys.executable, "-IB", SCRIPTS / script, *args], capture_output=True, timeout=460)
    if reject:
        check(p.returncode == 1 and not p.stdout and reject.encode() in p.stderr, (reject, p.stderr[-340:]))
        return None
    check(p.returncode == 0 and not p.stderr, (script, p.stderr[-390:]))
    return json.loads(p.stdout)


def label(i):
    return sha(str(i).encode())


def example():
    def method(i):
        return dict(library=label(500), profile=label(501), procedure=label(i),
                    arguments=[label(61), label(61), label(62)])

    def answer(i):
        return dict(version=label(i), statement=label(21), term=label(i + 4),
                    earlier=[label(91), label(91), label(92)])

    return dict(schema="nyestack.schedule/1", head=label(44), policy=label(45), reader=label(46), tariff=label(47),
                grants=[method(i) for i in (1, 2, 3, 5)], live=[answer(11)],
                notes=[dict(call=method(i), rows=[answer(j) for j in rows])
                       for i, rows in ((1, [11]), (2, []), (4, [11]), (5, [11, 12]))],
                attempts=[dict(id=label(i), cost=fee, outcome=state)
                          for i, fee, state in ((72, 3, "failed"), (73, 5, "held"), (74, 4, "checked"))],
                order=[dict(id=label(j + 80), call=method(i), cost=c)
                       for j, (i, c) in enumerate(((1, 2), (2, 3), (3, 5), (1, 7), (4, 11), (5, 13)))],
                overhead=2, cap=43)


def schedules(lean, provider, pins, pack):
    cli = ["--lean", lean, "--provider-pin", provider, "--tool-pin", pins, "--trusted-local"]
    checks = []
    with TemporaryDirectory() as tmp:
        path = Path(tmp).resolve() / "view.json"

        def run(data, positions, cost, fits, reject=None, forced=None):
            raw = data if isinstance(data, bytes) else encode(data)
            path.write_bytes(raw)
            receipt = read("proof_schedule.py", *cli, "--frame", path, "--pin", forced or sha(raw), reject=reject)
            check(path.read_bytes() == raw, "read-only frame")
            if reject:
                checks.append(reject)
                return
            digest = receipt.pop("receipt")
            check(key(receipt) == digest and receipt["input"] == sha(raw) and receipt["state"] == "advisory"
                  and receipt["provider"] == provider and key(receipt["tools"]) == pins
                  and receipt["positions"] == positions and receipt["first"] == (positions[0] if positions else None)
                  and receipt["quoted"] == cost and receipt["fits"] is fits and receipt["spent"] == 12
                  and receipt["overhead"] == 2, ("receipt", len(checks)))
            check({Path(n).stem for n in receipt["sources"]} == {"Schedule", "Restart", "AttemptBudget"}
                  and all(pack["modules"].get(n) == v for n, v in receipt["sources"].items()), "schedule closure")
            checks.append(digest)

        frame = example()
        run(frame, [2, 4, 5], 43, True)
        run(frame, [2, 4, 5], 43, True)
        check(checks[0] == checks[1], "cold replay")
        run(dict(frame, cap=42), [2, 4, 5], 43, False)
        run(dict(frame, live=[]), [0, 2, 3, 4, 5], 52, False)
        run(dict(frame, grants=[]), list(range(6)), 55, False)
        run(dict(frame, order=frame["order"][:2]), [], 14, True)
        run(dict(frame, order=[], cap=13), [], 14, False)
        changed = example()
        changed["order"][0]["call"]["arguments"].reverse()
        run(changed, [0, 2, 4, 5], 45, False)
        changed = example()
        changed["live"][0].update(version=label(60), term=label(300))
        run(changed, [0, 2, 3, 4, 5], 52, False)
        changed = example()
        changed["order"][3]["call"]["library"] = label(502)
        run(changed, [2, 3, 4, 5], 50, False)
        changed = example()
        changed["order"][1]["call"]["profile"] = label(503)
        run(changed, [1, 2, 4, 5], 46, False)
        proposals = [dict(frame["order"][2], id=label(i + 180)) for i in range(16)]
        run(dict(frame, order=proposals), list(range(16)), 94, False)
        accepted = len(checks)
        for data, diagnostic in [
            (dict(frame, attempts=frame["attempts"] * 2), "attempts"),
            (dict(frame, order=frame["order"] * 2), "order[6].id"),
            (dict(frame, notes=frame["notes"] * 2), "notes[4]"),
            (dict(frame, grants=frame["grants"] * 2), "grants[4]"),
            (dict(frame, live=frame["live"] * 2), "live[1]"),
            (dict(frame, cap=True), "cap"),
            (dict(frame, overhead=-1), "overhead"),
            (dict(frame, order=frame["order"] * 3), "order"),
            (dict(frame, policy="unreviewed"), "policy"),
            (dict(frame, schema="nyestack.schedule/2"), "schema"),
            (dict(frame, extra=True), "frame"),
            (dict(frame, notes=[dict(frame["notes"][0], rows=None)]), "notes[0].rows"),
            (b'{"head":1,"head":2}', "frame"),
        ]:
            run(data, None, None, None, diagnostic)
        run(frame, None, None, None, "frame", forced=label(99))
        for option in ("--provider-pin", "--tool-pin", "--trusted-local"):
            wrong = cli.copy()
            if option == "--trusted-local":
                wrong.remove(option)
            else:
                wrong[wrong.index(option) + 1] = label(99)
            location = "trust" if option == "--trusted-local" else option[2:]
            read("proof_schedule.py", *wrong, "--frame", path, "--pin", sha(path.read_bytes()), reject=location)
            checks.append(location)
        changed = example()
        changed["live"][0]["earlier"].reverse()
        run(changed, None, None, None, "live/notes.rows")
        changed = example()
        changed["order"][1]["id"] = frame["attempts"][0]["id"]
        run(changed, None, None, None, "order[1].id")
        # A host that silently changes the order or drops a retained call cannot get the same proof.
        result, model = project(frame)
        with TemporaryDirectory() as scratch:
            kernel = Replay(Path(scratch).resolve(), lean)
            for name in ("Restart", "AttemptBudget", "Schedule"):
                kernel.check(name, pack["sources"][name + ".lean"].encode(), b"")
            good, logs = certificate(frame, model, result)
            kernel.check("ScheduleControl", good, logs)
            for field, value in [("positions", [4, 2, 5]), ("first", 4), ("quoted", 40), ("fits", False)]:
                bad, logs = certificate(frame, model, dict(result, **{field: value}))
                try:
                    kernel.check("AlteredAdvice", bad, logs)
                except Refusal as e:
                    check(e.field == "AlteredAdvice", field)
                else:
                    raise ValueError(f"{field}: recompute the schedule in Lean and reject the altered answer.")
    return dict(accepted=accepted, held=len(checks) - accepted, corrupted=4, outcomes=key(checks))


def main(lean, checkout):
    provider = sha((SCRIPTS.parent / "references/capability-index.json").read_bytes())
    pin = key(tools(lean, Inputs()))
    lib = "proof_library.py"
    pack = read(lib, "show", *OWNERS, "--sources")
    check(pack["state"] == "inventory" and pack["provider"] == provider, "provider")
    check({k: v["guides"] for k, v in pack["entries"].items()} == OWNERS, "owners")
    roots = {r["theorem"] for v in pack["entries"].values() for r in references(v)}
    check(len(roots) == 112 and len(pack["sources"]) == len(pack["modules"]) == 22, "root set")
    for path, digest in pack["modules"].items():
        check(sha(pack["sources"][Path(path).name].encode()) == digest, path)
        if checkout:
            check(sha((ROOT / path).read_bytes()) == digest, path)
    found = read(lib, "find", "--guide", "measure-predictive-complexity", "--have", "coherent-cylinders")["matches"]
    check(found["forecast"]["missing"] == ["allowed-histories", "fixed-denominator", "exact-classes"], "premises")
    result = read(lib, "replay", *OWNERS, "--trusted-local", "--pin", provider, "--tool-pin", pin, "--lean", lean)
    digest = result.pop("receipt")
    check(digest == key(result) and result["provider"] == provider and result["state"] == "replayed"
          and key(result["tools"]) == pin and result["modules"] == pack["modules"] and not result["axioms"]
          and result["entries"] == {k: key(v) for k, v in pack["entries"].items()}
          and set(result["roots"]) == roots and len(result["roots"]) == len(roots), "receipt")
    host = schedules(lean, provider, pin, pack)
    print(json.dumps(dict(entries=len(OWNERS), modules=len(pack["modules"]), roots=len(roots),
                          lean=result["lean"], receipt=digest, schedules=host)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--checkout", action="store_true")
    args = parser.parse_args()
    main(args.lean, args.checkout)
