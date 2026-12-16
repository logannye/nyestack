"""Compare Lean permits with the shipped gate on a bounded domain of independently enumerated inputs."""

import argparse
from itertools import combinations, product
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "skills/engineering-mode/scripts/verification_gate.py"
LEAN = ROOT / "examples/verification/formal/Acceptance.lean"
IDS = (1, 2, 3)
CURRENT = (2, 22)


def subsets(items):
    return [part for n in range(len(items) + 1) for part in combinations(items, n)]


def make_subject(repo):
    env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@localhost",
           "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@localhost"}

    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], env=env, text=True, timeout=10).strip()

    git("init", "-q")
    policy = repo / ".nyestack/guarantees.json"
    policy.parent.mkdir()
    policy.write_text(json.dumps({"version": 1, "guarantees": [
        {"id": f"rule{i}", "paths": [f"src/rule{i}"], "skills": ["verify-contracts"],
         "stages": {"merge": [{"id": "observed", "issuer": "observer"}]}} for i in IDS]}))
    git("add", ".")
    git("commit", "-qm", "fixed registry")
    base = git("rev-parse", "HEAD")
    (repo / "docs.txt").write_text("fixed candidate")
    git("add", ".")
    git("commit", "-qm", "candidate")
    head = git("rev-parse", "HEAD")
    candidate = git("commit-tree", f"{head}^{{tree}}", "-p", base, "-p", head, "-m", "combined")
    return base, head, candidate


def cases(repo):
    gate = run_path(str(GATE))
    base, head, candidate = make_subject(repo)

    def plan(required, identity):
        generation, config = identity
        context = {"target": "example:main", "generation": generation, "config_sha256": f"{config:064x}"}
        return gate["build_plan"](repo, base, head, candidate, "merge", context,
                                  [f"rule{i}" for i in required])

    def observe(i, at):
        return {"version": 1, "guarantee": f"rule{i}", "check": "observed", "issuer": "observer",
                "status": "pass", "plan_sha256": at["plan_sha256"], "evidence_sha256": f"{i:064x}"}

    rows = []
    for required in subsets(IDS)[1:]:
        current = plan(required, CURRENT)
        assigned = [(r["guarantee"], r["check"], r["issuer"]) for r in current["obligations"]]
        if assigned != [(f"rule{i}", "observed", "observer") for i in required]:
            raise ValueError(f"shipping planner did not assign precisely the expected checks {required}")
        for identity in product((1, 2), (11, 22)):
            at = plan(required, identity)
            if (at["plan_sha256"] == current["plan_sha256"]) != (identity == CURRENT):
                raise ValueError(f"shipping planner collapsed or changed the input identity {identity} for {required}")
            for passed in subsets(required):
                receipts = [observe(i, at) for i in reversed(passed)]
                result = gate["decide"](current, receipts)
                rows.append((required, passed, identity, result["verdict"], "shared"))
    current = plan((1,), CURRENT)
    for passed, label in (((1, 1), "duplicate"), ((1, 2), "unsolicited")):
        result = gate["decide"](current, [observe(i, current) for i in passed])
        rows.append(((1,), passed, CURRENT, result["verdict"], label))
    return rows


def lean_outcomes(binary, root, rows):
    version = subprocess.check_output([binary, "--version"], text=True, timeout=30).strip()
    if "version 4.29.1," not in version or "f72c35b3f637c8c6571d353742168ab66cc22c00" not in version:
        raise ValueError(f"expected pinned Lean 4.29.1 at f72c35b3, got {version}")
    definitions = LEAN.read_bytes()
    runner = root / "Compare.lean"
    expressions = []
    for i, (required, passed, (generation, config), _, _) in enumerate(rows):
        expressions.append(f'#eval IO.println ("NYECASE {i} " ++ toString (NyeStack.permits '
                           f'⟨{CURRENT[0]}, {CURRENT[1]}, {list(required)}⟩ '
                           f'⟨{generation}, {config}, {list(passed)}⟩))')
    runner.write_bytes(definitions + b"\n" + "\n".join(expressions).encode("utf-8") + b"\n")
    out = subprocess.run([binary, str(runner)], cwd=root, text=True, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, timeout=90)
    if out.returncode != 0:
        raise ValueError(f"Lean could not check the theorem and evaluate the cases:\n{out.stdout}")
    values = {}
    for line in out.stdout.splitlines():
        if line.startswith("NYECASE "):
            _, index, value = line.split()
            number = int(index)
            if number in values or value not in ("true", "false"):
                raise ValueError(f"invalid or duplicate Lean outcome: {line}")
            values[number] = value == "true"
    if set(values) != set(range(len(rows))):
        raise ValueError("Lean returned missing or unexpected case ids")
    return values


def normalized(binary, root):
    """The ID projection is injective on this fixture. All plan digests come from the production planner."""
    repo = root / "normalized"
    repo.mkdir()
    gate = run_path(str(GATE))
    base, head, candidate = make_subject(repo)
    rows, groups, accepted = [], [], 0
    for required in ((), (1,), (1, 2)):
        def plan(at):
            generation, config = at
            ctx = {"target": "example:main", "generation": generation, "config_sha256": f"{config:064x}"}
            return gate["build_plan"](repo, base, head, candidate, "merge", ctx, [f"rule{i}" for i in required])

        plans = [plan(at) for at in (CURRENT, (1, 22), (2, 11))]
        current = plans[0]
        if len({entry["plan_sha256"] for entry in plans}) != 3:
            raise ValueError("Changing generation or configuration alone must change the plan identity")
        if current["obligations"] != [{"guarantee": f"rule{i}", "check": "observed", "issuer": "observer"}
                                      for i in required]:
            raise ValueError(f"Unexpected planner output {current['obligations']}")
        # obligation 4 is the same guarantee under an unrequested check.
        choices = [(i, 1, 0, 0) for i in (1, 2, 3, 4)]
        choices += [(i, 2, 0, 0) for i in (1, 2)]
        choices += [(i, 1, j, 0) for i in (1, 2) for j in (1, 2)]
        choices += [(i, 1, 0, j) for i in (1, 2) for j in (1, 2)]
        samples = [()] + [(c,) for c in choices] + list(product(choices, repeat=2))
        samples += list(product(choices[:2], repeat=3))
        expressions = []
        for sample in samples:
            receipts, encoded = [], []
            for i, issuer, at, status in sample:
                receipts.append({"version": 1, "guarantee": f"rule{i if i != 4 else 1}",
                                 "check": "observed" if i != 4 else "other",
                                 "issuer": "observer" if issuer == 1 else "substitute",
                                 "plan_sha256": plans[at]["plan_sha256"], "evidence_sha256": f"{i:064x}",
                                 "status": ("pass", "fail", "unknown")[status]})
                encoded.append(f"⟨{i}, {issuer}, {1 if at == 1 else 2}, {at}, {status}⟩")
            actual = gate["decide"](current, receipts)["verdict"]
            # Independent multiset oracle. Normalization, signature checking and storage are separate duties.
            expected = bool(required) and sorted(sample) == [(i, 1, 0, 0) for i in required]
            if actual != ("pass" if expected else "hold" if required or sample else "not-applicable"):
                raise ValueError(f"Gate disagrees with exact coverage on {required}, {sample}: {actual}")
            accepted += int(expected)
            rows.append((required, sample, expected))
            expressions.append("[" + ", ".join(encoded) + "]")
        for start in range(0, len(expressions), 25):
            fragment = ",".join(expressions[start:start + 25])
            wanted = str([(i, 1) for i in required])
            groups.append(f'#eval IO.println ("RECEIPTS " ++ toString '
                          f'(([{fragment}] : List (List Receipts.Row)).map (Receipts.accept {wanted} 2 0)))')
    code = root / "Normalized.lean"
    source = LEAN.with_name("Receipts.lean").read_text()
    code.write_text(source + "\n" + "\n".join(groups) + "\n")
    proc = subprocess.run([binary, str(code)], cwd=root, capture_output=True, text=True, timeout=90)
    if proc.returncode:
        raise ValueError((proc.stdout + proc.stderr)[:1200])
    values = [v for line in proc.stdout.splitlines() if line.startswith("RECEIPTS ")
              for v in json.loads(line.removeprefix("RECEIPTS "))]
    if len(values) != len(rows) or (len(rows), accepted) != (657, 3):
        raise ValueError(f"Missing receipt cases {len(values)}, {len(rows)}, {accepted}")
    for (required, sample, expected), actual in zip(rows, values):
        if actual is not expected:
            raise ValueError(f"Lean disagrees on {required}, {sample}, expected {expected}")
    print(json.dumps({"normalized_cases": len(rows), "passes": accepted, "denials": len(rows) - accepted}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        repo = root / "repo"
        repo.mkdir()
        normalized(args.lean.resolve(), root)
        rows = cases(repo)
        lean = lean_outcomes(args.lean.resolve(), root, rows)
    counts = {"shared": 0, "accepted": 0, "held": 0, "intentional_differences": 0}
    for i, (required, passed, identity, actual, domain) in enumerate(rows):
        if domain == "shared":
            expected = "pass" if lean[i] else "hold"
            if actual != expected:
                raise ValueError(f"case {i}, required={required}, passed={passed}, identity={identity}: "
                                 f"Lean expects {expected}, shipping gate returns {actual}")
            counts["shared"] += 1
            counts["accepted" if lean[i] else "held"] += 1
        else:
            if actual != "hold" or not lean[i]:
                raise ValueError(f"{domain} receipt control: expected Lean membership true and the shipping gate to hold")
            counts["intentional_differences"] += 1
    if counts != {"shared": 104, "accepted": 7, "held": 97, "intentional_differences": 2}:
        raise ValueError(f"incomplete or vacuous comparison: {counts}")
    print(json.dumps(counts, sort_keys=True))


if __name__ == "__main__":
    main()
