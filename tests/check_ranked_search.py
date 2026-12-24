"""Check an independently specified table, counterexample, finite cross-check and failed certificates."""

import argparse
from copy import deepcopy
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_method_work as proposals
import ranked_search as r
from engine_io import Inputs, Refusal, Replay, encode, key, sha, tools
from ranked_certificate import source


def check(ok, field):
    if not ok:
        raise ValueError(f"{field}: unexpected proof search result. Recompute the ordered rows and rerun.")


def example(lean, case):
    attrs = dict(schema=r.SCHEMA, provider=r.provider(r.SKILLS)["provider"], tools=tools(lean, Inputs()),
                 request=key(case), theory=key("ordered-terms"), budget=512)
    if case == "parity":
        table = [sum(triple) % 2 for triple in product(range(2), repeat=3)]
        return dict(**attrs, ranks=[0, 1, 3], left=dict(tables=[[0], [1, 0], table], read=[1, 0]),
                    right=dict(tables=[[1], [1, 0], table], read=[0, 1]))
    # Addition with a positional coefficient, implemented in two numberings.
    forward = [(a + 2*b) % 3 for a, b in product(range(3), repeat=2)]
    coded = [((b + 2*a if case == "reverse" else a + 2*b) + 1) % 3 for a, b in product(range(3), repeat=2)]
    return dict(**attrs, ranks=[0, 0, 1, 2], left=dict(tables=[[0], [1], [1, 2, 0], forward], read=[0, 0, 1]),
                right=dict(tables=[[1], [2], [1, 2, 0], coded], read=[1, 0, 0]))


def public(spec, lean, emit=False):
    with TemporaryDirectory() as tmp:
        path = Path(tmp).resolve() / "problem"
        path.write_bytes(encode(spec))
        args = [sys.executable, "-IB", r.__file__, "--question", path, "--pin", sha(path.read_bytes()),
                "--trusted-local", "--lean", lean]
        if emit:
            args.append("--source")
        p = subprocess.run(args, cwd=path.parent, env={**os.environ, "LEAN_NUM_THREADS": "1"},
                           capture_output=True, timeout=420)
        check(not p.returncode and not p.stderr, f"public CLI {p.stderr[:480]!r}")
        return p.stdout if emit else json.loads(p.stdout)


RECEIVER = b"""import Result
open LocalCertificate NyeStack.Ranked
def later : Nat -> Tree sig -> Tree sig
  | 0, t => t
  | n+1, t => later n (.node .f2 (fun _ => t))
theorem resumed (n : Nat) (t : Tree sig) :
    rightRead (fold right (later n t)) = leftRead (fold left (later n t)) :=
  (answer (later n t)).symm
"""


def resume(spec, receipt, lean):
    plan = proposals.fixture(lean)
    plan["theory"] = spec["theory"]
    owner = key([plan[n] for n in ("run", "consumer", "purpose", "theory")])
    plan["signature"] = [dict(args=[], result=0), dict(args=[0], result=1), dict(args=[], result=1)]
    initial = plan["previous"]
    initial["clients"] = initial["clients"][:1]
    initial["methods"] = initial["methods"][:1]
    initial["evidence"] = []
    initial["methods"][0]["reader"] = owner
    initial["methods"][0]["body"].update(conclusion=[1, dict(variable=0, sort=0)], ports=[[2]], record=sha(RECEIVER))
    client = initial["clients"][0]
    client.update(goal=[1, [0]], profile=dict(client["profile"], assumptions=key(spec), domain=spec["theory"]))
    initial["methods"][0]["body"]["profile"] = client["profile"]
    client["choices"][0].update(pins=[None], request=key([spec["request"], sha(RECEIVER)]))
    result = receipt["evidence"]["source"]
    current = deepcopy(initial)
    current.update(head=key([initial["head"], result]), acquisition=key(receipt), epoch=initial["epoch"]+1)
    current["evidence"].append(dict(reader=owner, body=dict(version=key(receipt), state="usable", origin=spec["request"],
                                                           goal=[2], profile=client["profile"], answer=result,
                                                           earlier=[])))
    current["clients"][0]["choices"][0]["pins"] = [key(receipt)]
    plan["current"] = current
    out = proposals.cli(plan, lean)
    check(out["wake"][0]["cause"][-1] == dict(before="premises", after="replay-required", method=key("law")),
          "previously blocked application")
    selection = proposals.find(out["projection"])
    check(selection["ports"][0]["selected"] == key(receipt) and selection["record"] == sha(RECEIVER), "link")
    check(selection["spent"] == 2 and out["authority"] == "none", "earlier work")
    raw = public(spec, lean, emit=True)
    check(sha(raw) == result, "replayed source")
    with TemporaryDirectory() as tmp:
        runner = Replay(Path(tmp).resolve(), lean)
        for n in ("Ranked", "Images"):
            runner.check(n, (r.REFS / (n + ".lean")).read_bytes(), b"")
        runner.check("Result", raw, b"")
        runner.check("Use", RECEIVER, b"")
        runner.check("Independent", b"import Use\n#print axioms resumed\n", b"'resumed' does not depend on any axioms\n")
        wrong = deepcopy(spec)
        wrong["right"]["tables"][3][5] = (wrong["right"]["tables"][3][5] + 1) % 3
        try:
            runner.check("Changed", r.correspond(wrong, "proved").encode(), b"")
        except Refusal as exc:
            check(exc.field == "Changed", "changed operator")
        else:
            check(False, "different receiver accepted")
    current["evidence"][0]["body"]["state"] = "withdrawn"
    check(proposals.find(proposals.work.prepare(plan)[0])["reason"] == "premises", "withdrawn application")


def small(spec):
    """Independently test the unary case. A pair of two-state machines has at most four states."""
    machines = [dict(tables=[[z], [s, t]], read=[a, b]) for z, s, t, a, b in product(range(2), repeat=5)]

    def stream(model):
        x = model["tables"][0][0]
        result = []
        for _ in range(4):
            result.append(model["read"][x])
            x = model["tables"][1][x]
        return result

    counts = dict(proved=0, refuted=0)
    for left, right in product(machines, repeat=2):
        out = r.search(dict(spec, ranks=[0, 1], left=left, right=right))
        expected = "proved" if stream(left) == stream(right) else "refuted"
        check(out["verdict"] == expected, "independent unary enumeration")
        counts[expected] += 1
    check(sum(counts.values()) == 1024 and all(counts.values()), "two-state cardinality")
    return counts


def reject(spec, field):
    try:
        r.search(spec)
    except Refusal as exc:
        check(exc.field == field, f"expected {field}, got {exc.field}")
        return
    check(False, "accepted " + field)


def verify(lean):
    inputs = example(lean, "residue")
    ok = public(inputs, lean)
    check(ok["verdict"] == "proved" and ok["authority"] == "none", "agreement")
    check(ok["separating_context"] and ok["witness"] is None and ok["charged"] == 15, "context cost")
    check(ok["maps"] == [[0, 1], [1, 2], [2, 0]], "image")
    check("LocalCertificate.lost" in ok["evidence"]["roots"], "loss theorem")
    resume(inputs, ok, lean)
    bad = public(example(lean, "reverse"), lean)
    check(bad["verdict"] == "refuted" and bad["witness"] is not None, "order")
    check(bad["trace"][bad["witness"]] == [3, [0, 1]], "independent witness")
    other = public(example(lean, "parity"), lean)
    check(other["verdict"] == "proved" and len(other["maps"]) == 2, "ternary parity")
    limited = public(dict(inputs, budget=4), lean)
    check(limited["verdict"] == "open" and limited["charged"] == 4 and limited["evidence"] is None,
          "insufficient search budget")
    changed = deepcopy(inputs)
    changed["left"]["read"][0] = 1
    check(r.search(changed)["verdict"] == "refuted", "observation")
    reject(dict(inputs, ranks=[1]), "ranks")
    reject(dict(inputs, budget=True), "budget")
    for wrong in ([0] * 8, [0] * 10, [0] * 8 + [3], [0] * 8 + [False]):
        moved = deepcopy(inputs)
        moved["left"]["tables"][3] = wrong
        reject(moved, "left.tables[3]")
    result = r.search(inputs)
    proof, _ = source(inputs, result)
    check(sha(proof) == ok["evidence"]["source"], "stable reconstruction")
    result["image"][3][(0, 1)] = 1
    corrupt, _ = source(inputs, result)
    check(proof != corrupt, "test is sensitive to witness")
    with TemporaryDirectory() as tmp:
        runner = Replay(Path(tmp).resolve(), lean)
        for n in ("Ranked", "Images"):
            runner.check(n, (r.REFS / (n + ".lean")).read_bytes(), b"")
        try:
            runner.check("Result", corrupt, b"")
        except Refusal as exc:
            check(exc.field == "Result", "mutation diagnostic")
        else:
            check(False, "changed law")
    print(json.dumps(dict(unary=small(inputs), certificates=3, open=1, changed_row="rejected")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lean", required=True, type=Path)
    args = parser.parse_args()
    verify(args.lean)
