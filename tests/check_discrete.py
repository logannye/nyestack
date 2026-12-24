"""Replay discrete obligations through the installed interface and compare selected program outputs."""

import argparse
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS.resolve()))

from engine_io import Inputs, Refusal, Replay, key, sha, tools  # noqa: E402
from engine_removal import closure  # noqa: E402
from lint_source import diagnostics  # noqa: E402
from proof_catalog import references  # noqa: E402

# These names and owners are checked independently of the table being loaded.
OWNERS = {
    "reservations": "design-concurrency",
    "keyset": "engineer-databases",
    "trace-reduction": "test-stateful-features",
    "publication": "verify-atomics",
    "restart": "automate-change",
    "forbidden-path": "enforce-architecture",
    "lint-location": "enforce-lint-rules",
    "reversal": "model-domain",
    "mutation-credit": "test-contract",
    "live-bytes": "design-rust-systems",
    "vector-tail": "optimize-kernels",
    "borrow-return": "verify-memory-safety",
    "shard-order": "design-algorithms",
    "multiplier": "perform-symbolic-computation",
    "three-products": "verify-algebraic-algorithms",
    "definability": "analyze-definability",
    "positive-word": "prove-decidability-reductions",
    "shortest-reset": "analyze-automata-and-words",
    "materialization": "verify-model-simulations",
    "observation-policy": "certify-game-strategies",
    "unilateral": "analyze-strategic-interactions",
}


def check(ok, where):
    if not ok:
        raise ValueError(f"{where}: discrete receipt mismatch. Restore this fixture and rerun check_discrete.py.")


def call(*args):
    p = subprocess.run([sys.executable, "-IB", SCRIPTS / "proof_library.py", *args],
                       capture_output=True, timeout=420)
    check(p.returncode == 0 and not p.stderr, (args[0], p.stderr[-400:], p.stdout[-400:]))
    return json.loads(p.stdout)


def refused(fn, policy, facts, location, reason):
    try:
        fn(policy, facts)
    except ValueError as error:
        check(location in str(error) and reason in str(error), error)
        return
    raise ValueError(f"{location}: missing {reason} refusal. Restore the public check and replay.")


def lifetime(claims):
    # Same cancellation trace as AllocationUse.drainedRead, with alignment checked at the adapter.
    fn = run_path(str(ROOT / "skills/verify-memory-safety/scripts/check.py"))["check"]
    policy = dict(owner="owner", readers=["worker"], width=2, mode="cancel", buffer="buffer.1")
    events = [["allocate", "owner", 8, 2], ["initialize", "owner", 6], ["borrow", "worker"],
              ["cancel", "owner"], ["read", "worker", 2, 4], ["return", "worker"], ["free", "owner"]]
    report = fn(policy, dict(buffer="buffer.1", events=events))
    check(report == dict(buffer="buffer.1", peak_borrows=1, reads=1, reads_after_cancel=1), "canceled read")
    early = events[:4] + [events[-1]] + events[4:-1]
    refused(fn, policy, dict(buffer="buffer.1", events=early), "facts.events[4]", "early free")
    valid = invalid = 0
    for start, count in product(range(9), range(9)):
        variant = deepcopy(events)
        variant[4][2:] = [start, count]
        facts = dict(buffer="buffer.1", events=variant)
        if start % 2 == count % 2 == 0 and count and start + count <= 6:
            check(fn(policy, facts) == report, (start, count))
            claims.append(f"readOK {start} {count} = true")
            valid += 1
        else:
            refused(fn, policy, facts, "facts.events[4]", "unsafe range")
            claims.append(f"readOK {start} {count} = false")
            invalid += 1
    check((valid, invalid) == (6, 75), "alignment and initialization")
    return [valid, invalid, 1]


def publication(claims):
    module = run_path(str(ROOT / "skills/verify-atomics/scripts/check.py"))
    policy, facts, _ = module["example"]()
    fn = module["check"]
    pairs = 0
    for release, acquire in product(("relaxed", "release", "seq_cst"), ("relaxed", "acquire", "seq_cst")):
        trace = deepcopy(facts)
        trace["threads"]["worker"][1][2] = release
        trace["threads"]["ui"][0][2] = acquire
        args = f"{release != 'relaxed'} {acquire != 'relaxed'}".lower()
        if "relaxed" in (release, acquire):
            claims.append(f"synchronized {args} = false")
            refused(fn, policy, trace, "facts.threads.ui", "ordering argument")
        else:
            check(fn(policy, trace) == dict(release_acquire=1, shared_mutex=0), (release, acquire))
            claims.append(f"synchronized {args} = true")
            pairs += 1
    check(pairs == 4, "synchronized pairs")
    return [pairs, 9 - pairs]


def source(claims):
    sample = (b"try:\n    pass\nexcept ValueError:\n    try:\n        pass\n"
              b"    # a pending callback\n    except:\n        pass\n"
              b"except RuntimeError:\n    pass\nexcept:\n    pass\n")
    issues = diagnostics("callback.py", sample)
    check(sorted(r[:3] for r in issues) == [(7, 5, "NYE001"), (11, 1, "NYE001")], "bare handler locations")
    check(not diagnostics("handled.py", sample.replace(b"except:", b"except LookupError:")), "typed handlers")
    check(diagnostics("syntax.py", sample + b"try:\n")[0][2] == "NYE000", "incomplete parse")
    positions = [(r[0], r[1]) for r in sorted(issues)]
    claims.append(f"violations NyeStack.ChangeUse.input = {positions}")
    edges = [(0, 1), (1, 3), (1, 2)]
    check(closure([0], edges) == ({0, 1, 2, 3}, edges), "indirect caller")
    check(closure([0], list(reversed(edges)))[0] == {0, 1, 2, 3}, "reversed edge order")
    check(closure([0], [(0, 1), (1, 2)])[0] == {0, 1, 2}, "missing edge changes the premise")
    for order in (edges, edges[::-1], [(0, 1), (1, 2)]):
        reached, trail = closure([0], order)
        claims.append(f"indirect true [0] {order} {trail} 3 = some {str(3 in reached).lower()}")
    return [list(r[:3]) for r in sorted(issues)]


def compare_program(lean, pack, claims):
    """Use literal program results as Lean goals. Inputs are fixed small integers and checked Booleans."""
    roots = [f"ProgramProbe.observed{i}" for i in range(len(claims))]
    lines = ["import ProgramBoundary", "import ChangeUse", "open NyeStack.ProgramBoundary NyeStack.Rulebook"]
    for n, goal in zip(roots, claims):
        lines.extend([f"theorem {n} : {goal} := rfl", f"#print axioms {n}"])
    body = ("\n".join(lines) + "\n").encode()
    output = "".join(f"'{n}' does not depend on any axioms\n" for n in roots).encode()
    with TemporaryDirectory() as scratch:
        engine = Replay(Path(scratch).resolve(), lean)
        for name in ("Ownership", "Lifetime", "ProgramBoundary", "Erasure", "Rulebook", "ChangeUse"):
            engine.check(name, pack["sources"][name + ".lean"].encode(), b"")
        engine.check("ProgramProbe", body, output)
        check(b"readOK 2 4 = true" in body, "positive control")
        try:
            engine.check("IncorrectProbe", body.replace(b"readOK 2 4 = true", b"readOK 2 4 = false"), output)
        except Refusal:
            diagnostic = (engine.root / "diagnostic").read_bytes()
            check(b"readOK 2 4 = false" in diagnostic and b"error" in diagnostic, "failed read control")
        else:
            raise ValueError("The changed read verdict survived replay. Repair the observer and rerun.")
    return dict(checked=len(claims), source=sha(body), rejected=1)


def main(lean, checkout):
    claims = []
    host = dict(lifetime=lifetime(claims), publication=publication(claims), diagnostics=source(claims))
    provider = sha((SCRIPTS.parent / "references/capability-index.json").read_bytes())
    pin = key(tools(lean, Inputs()))
    pack = call("show", *OWNERS, "--sources")
    check(pack["state"] == "inventory" and pack["provider"] == provider, "provider")
    check({k: v["guides"] for k, v in pack["entries"].items()} == {k: [v] for k, v in OWNERS.items()}, "guides")
    roots = set()
    for label, row in pack["entries"].items():
        check(row["application"]["path"].startswith("examples/verification/discrete/"), label)
        for ref in references(row):
            check(ref["path"] in pack["modules"], ref)
            roots.add(ref["theorem"])
    check(len(roots) == 125 and len(pack["sources"]) == len(pack["modules"]) == 19, "root set")
    for path, digest in pack["modules"].items():
        check(sha(pack["sources"][Path(path).name].encode()) == digest, path)
        if checkout:
            check(sha((ROOT / path).read_bytes()) == digest, path)
    found = call("find", "--guide", "verify-memory-safety", "--have", "initialized-prefix")["matches"]
    check(found["borrow-return"]["missing"] == ["unique-ticket", "trace", "capacity"], "unsatisfied obligations")
    result = call("replay", *OWNERS, "--trusted-local", "--pin", provider, "--tool-pin", pin, "--lean", lean)
    digest = result.pop("receipt")
    check(digest == key(result) and result["provider"] == provider and result["state"] == "replayed"
          and key(result["tools"]) == pin and result["modules"] == pack["modules"] and not result["axioms"]
          and result["entries"] == {k: key(v) for k, v in pack["entries"].items()}
          and set(result["roots"]) == roots and len(result["roots"]) == len(roots), "receipt")
    check(len(claims) == 94, "program roster")
    host["replay"] = compare_program(lean, pack, claims)
    print(json.dumps(dict(entries=len(OWNERS), modules=len(pack["modules"]), roots=len(roots),
                          lean=result["lean"], receipt=digest, program=host)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--checkout", action="store_true")
    args = parser.parse_args()
    main(args.lean, args.checkout)
