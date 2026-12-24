"""Test the public sharp bound, its exact obstruction, bad certificates and units."""

import argparse
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))

import engine_bounds as receiver  # noqa: E402
from engine_io import Inputs, Replay, encode, key, tools  # noqa: E402


def check(value, where):
    if not value:
        raise ValueError(f"{where}: unexpected conclusion. Replay the exact relation and both witnesses.")


def public(root, lean, policy, rows, error=None, pin=None):
    (root / "policy").write_bytes(encode(policy))
    (root / "relation").write_bytes(encode(rows))
    args = [sys.executable, "-IB", receiver.__file__, "--policy", root / "policy", "--pin", pin or key(policy),
            "--relation", root / "relation", "--lean", lean, "--trusted-local"]
    p = subprocess.run(args, cwd=root, capture_output=True, timeout=480)
    if error:
        check(p.returncode == 2 and not p.stdout and (error + ": NYE-READ-01").encode() in p.stderr, p.stderr[:240])
        return
    check(p.returncode == 0 and not p.stderr, p.stderr[:300])
    result = json.loads(p.stdout)
    check(result["policy"] == key(policy) and result["relation"] == key(rows) and result["authority"] == "none",
          "identities")
    return result


def rejects(root, lean, rows, p, good):
    replay = Replay(root, lean)
    for name in ("WordTransport", "Observation", "Envelope"):
        replay.check(name, (receiver.REFS / (name + ".lean")).read_bytes(), b"")
    units = p["context"]["units"]
    cases = []
    altered = deepcopy(good)
    altered["rule"][0][1] += 1
    cases.append(receiver.term(rows, units, altered, 1))
    altered = deepcopy(good)
    altered["witness"][1] = altered["witness"][0]
    cases.append(receiver.term(rows, units, altered, 1))
    altered = deepcopy(good)
    altered["minimum"] += 1
    cases.append(receiver.term(rows, units, altered, 1))
    cases.append(b"import WordTransport\nopen NyeStack.WordTransport\n"
                 b"def bad (x : Reading (0:Nat)) : Reading (1:Nat) := x\n")
    for raw in cases:
        (root / "Altered.lean").write_bytes(raw)
        proc = subprocess.run([lean, "-j1", "Altered.lean"], env=replay.env, cwd=root, capture_output=True, timeout=120)
        check(proc.returncode == 1 and b"error:" in proc.stdout and b"mismatch" in proc.stdout.lower(),
              proc.stdout[:230])


def enumeration():
    # Try all two-symbol readouts with values 0..2 for every nonempty relation in the small model.
    alphabet = list(product(range(2), range(3)))
    for mask in range(1, 1 << len(alphabet)):
        rows = [x for i, x in enumerate(alphabet) if mask & (1 << i)]
        solution = receiver.propose(rows)
        best = min(max(y - d[x] for x, y in rows)
                   for d in product(range(3), repeat=2) if all(d[x] <= y for x, y in rows))
        check(solution["minimum"] == best, f"model {mask}")
        rule = dict(solution["rule"])
        check(all(rule[x] <= y <= rule[x] + best for x, y in rows), "decoder")


def verify(lean):
    enumeration()
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        rows = [[1, 2], [0, 1], [1, 3], [0, 0]]
        p = dict(schema=receiver.SCHEMA, provider=receiver.provider(receiver.SKILLS)["provider"],
                 tools=tools(lean, Inputs()), context={f: key(f) for f in receiver.CONTEXT.split()},
                 direction="lower", limit=1, relation=key(rows))
        good = public(root, lean, p, rows)
        check(good["status"] == "possible" and good["minimum"] == 1 and good["rule"] == [[0, 0], [1, 2]], "bound")
        a, b = (rows[i] for i in good["witness"])
        check(a[0] == b[0] and b[1] == a[1] + 1, "separating pair")
        print("certified minimum with distinct hidden readings", flush=True)
        bad = public(root, lean, dict(p, limit=0), rows)
        check(bad["status"] == "impossible" and bad["minimum"] == 1 and bad["proof"] != good["proof"], "sharpness")
        exact = [[i, 2**63 - 1 - i] for i in range(64)]
        closed = public(root, lean, dict(p, limit=0, relation=key(exact)), exact)
        check(closed["status"] == "possible" and closed["minimum"] == 0 and closed["rule"] == exact, "exact")
        public(root, lean, dict(p, direction="upper"), rows, "policy.direction")
        for field in ("units", "model", "assumptions", "observable"):
            other = deepcopy(p)
            del other["context"][field]
            public(root, lean, other, rows, "policy.context")
            other["context"][field] = key("different")
            public(root, lean, other, rows, "policy", key(p))
        public(root, lean, p, rows[:-1], "relation")
        for other in ([], exact + rows, [[True, 0]], [[0, -1]], [[1, 2**63]]):
            error = "relation" if len(other) != 1 else "relation[0]" + ("[0]" if other[0][0] is True else "[1]")
            public(root, lean, dict(p, relation=key(other)), other, error)
        rejects(root, lean, rows, p, good)
        print(json.dumps(dict(models=63, positive=2, obstruction=1, refusals=15, negative_terms=4)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lean", type=Path, required=True)
    verify(parser.parse_args().lean)
