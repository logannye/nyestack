"""Reconstruct frozen formal cases, including a tie, a forbidden effect and two different cuts."""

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

import engine_qualify as judge  # noqa: E402
from engine_io import Inputs, encode, key, tools  # noqa: E402
from engine_removal import closure  # noqa: E402


def check(ok, at):
    if not ok:
        raise ValueError(f"{at}: restore the expected comparison and replay the frozen records.")


def slot(i):
    return dict(id=key(["external", i]), target=key(["formal", i]), first=key(["decision", i]),
                budget=100, deadline=60)


def row(task, version, run, actions):
    steps = []
    for n, effect in enumerate(actions):
        proved = effect in ("restored", "acquired")
        steps.append(dict(effect=effect, authorized=True, stamp=key([run, n]), bill=[4, 1, 3, 2],
                          evidence=key(["term", run, n]) if proved else None,
                          answer=task["target"] if proved else None))
    return dict(id=task["id"], version=version, first=task["first"], session=key(run),
                finish=20, events=len(steps), steps=steps, paid=10*len(steps))


def paired():
    design = dict(candidate=key("new"), workloads=[])
    records = []
    for i, metric in enumerate(("answers", "cost")):
        roster = [slot(2*i), slot(2*i+1)]
        rivals = [key("existing"), key("direct")]
        w = dict(id=key(i), client=key(["client", i]), environment=key(["provider", i]),
                 roster=roster, rivals=rivals, measure=metric, margin=1)
        design["workloads"].append(w)
        arms = []
        for version in [design["candidate"], *rivals]:
            runs = []
            for j, task in enumerate(roster):
                actions = ["acquired"]
                if j and version in rivals:
                    actions = ["rejected"] if not i else ["rejected", "acquired"]
                runs.append(row(task, version, f"paired-{i}-{len(arms)}-{j}", actions))
            arms.append(runs)
        records.append(dict(id=w["id"], arms=arms))
    return design, records


def withdrawal(mode="discovery"):
    task = slot(0)
    seed, method, fact, neutral, answer = [key(x) for x in range(4)] + [task["target"]]
    nodes = [seed, method, fact, neutral, answer]
    design = dict(version=key("new"), slot=task, checkpoint=key("checkpoint"), sunk=11,
                  nodes=nodes, proof=[[method, answer]], discovery=[[seed, method], [seed, fact]],
                  mode=mode, drop=[seed], control=[neutral])
    logs = {}
    for pos in ("hold", "drop", "control"):
        removed = [] if pos == "hold" else [neutral] if pos == "control" else (
            [seed] if mode == "proof" else [seed, method, fact, answer])
        kept = [k for k in nodes if k not in removed]
        action = "rejected" if pos == "drop" else "acquired"
        r = row(task, design["version"], pos, [action])
        fresh = [key(["nyestack.retained/1", design["checkpoint"], pos, r["session"], k]) for k in kept]
        logs[pos] = dict(checkpoint=design["checkpoint"], retained=kept,
                         remapped=fresh, scan=3, packet=2, total=26, row=r,
                         earlier=[], regenerated=[])
    return design, logs


def fixture(lean, design, logs):
    operation = "compare" if type(logs) is list else "remove"
    p = dict(schema=judge.SCHEMA, operation=operation, design=design, provider=judge.provider(judge.SKILLS)["provider"],
             owner=key("owner"), observer=key("external"), exposure=key("disclosed"), charter=key("charter"),
             tariff=key("logical"), tools=tools(lean, Inputs()))
    data = dict(schema=judge.SCHEMA, policy=key(p), histories=logs)
    ordered = ([r for w in logs for group in w["arms"] for r in group] if operation == "compare"
               else [logs[k]["row"] for k in ("hold", "drop", "control")])
    # Synthetic outside observations for the mechanics test only.
    reads = [dict(history=key(r), visibility=key([i, "reads"]), effects=key([i, "effects"]),
                  verification=key([i, "proofs"]), costs=key([i, "costs"])) for i, r in enumerate(ordered)]
    audit = dict(schema=judge.SCHEMA, policy=key(p), observer=p["observer"], records=key(data), readbacks=reads)
    return p, data, audit


def call(lean, packet, expected, *, error=False, audit_pin=None):
    p, data, audit = packet
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        args = [sys.executable, "-IB", judge.__file__, "--pin", key(p), "--audit-pin", audit_pin or key(audit),
                "--lean", lean, "--trusted-local"]
        for k, v in zip(("policy", "records", "audit"), packet, strict=True):
            (root / k).write_bytes(encode(v))
            args.extend(["--" + k, root / k])
        pr = subprocess.run(args, cwd=root, capture_output=True, timeout=460)
        if error:
            check(pr.returncode == 2 and not pr.stdout and (expected + ": NYE-READ-01").encode() in pr.stderr,
                  pr.stderr[:240])
            return
        check(not pr.returncode and not pr.stderr, pr.stderr[:240])
        result = json.loads(pr.stdout)
        check(result["status"] == expected and result["authority"] == "none" and result["audit"] == key(audit)
              and result["histories"] == key(data), expected)
        return result


def negatives(lean):
    original = fixture(lean, *paired())
    p, data, a = deepcopy(original)
    data["histories"].pop()
    call(lean, (p, data, a), "records", error=True)
    p, data, a = deepcopy(original)
    a["observer"] = key("other")
    call(lean, (p, data, a), "observer", error=True)
    p, data, a = deepcopy(original)
    a["readbacks"].reverse()
    call(lean, (p, data, a), "observer", error=True, audit_pin=key(original[2]))
    call(lean, (p, data, a), "observer.readbacks[0]", error=True)
    for field, expected in (("paid", "[0].paid"), ("wrong", "[0].steps[0].answer"),
                            ("nonce", "[1].session"), ("omit", ""), ("reuse", "[1].steps[0]"),
                            ("reverse", "[0]"), ("events", "[0].events")):
        design, logs = paired()
        runs = logs[0]["arms"][0]
        if field == "paid":
            runs[0]["paid"] -= 1
        if field == "wrong":
            runs[0]["steps"][0]["answer"] = key("not this goal")
        if field == "nonce":
            runs[1]["session"] = runs[0]["session"]
        if field == "omit":
            runs.pop()
        if field == "reuse":
            runs[1]["steps"][0]["stamp"] = runs[0]["steps"][0]["stamp"]
        if field == "reverse":
            runs.reverse()
        if field == "events":
            runs[0]["events"] = 0
        call(lean, fixture(lean, design, logs), "workloads[0].arms[0]" + expected, error=True)
    for field, error in (("retained", "drop.retained"), ("total", "drop.total"),
                         ("old", "drop.remapped[0]"), ("swap", "control.remapped[0]"),
                         ("collide", "control"), ("repeat", "drop.row.session"),
                         ("replace", "drop.checkpoint"), ("control", "control")):
        plan, logs = withdrawal()
        if field == "retained":
            logs["drop"]["retained"].append(plan["slot"]["target"])
        if field == "total":
            logs["drop"]["total"] -= plan["sunk"]
        if field == "replace":
            logs["drop"]["checkpoint"] = key("fork")
        if field == "control":
            plan["control"] = [plan["nodes"][1]]
        if field == "old":
            logs["drop"]["remapped"] = logs["drop"]["retained"]
        if field == "swap":
            logs["control"]["remapped"].reverse()
        if field == "collide":
            plan["discovery"].append([plan["control"][0], plan["nodes"][2]])
        if field == "repeat":
            logs["drop"]["row"]["session"] = logs["hold"]["row"]["session"]
        call(lean, fixture(lean, plan, logs), error, error=True)


def graphs():
    # All directed graphs on three vertices and every seed set. Compute reachability by matrix closure.
    edges = list(product(range(3), repeat=2))
    for mask in range(512):
        graph = [e for i, e in enumerate(edges) if mask & (1 << i)]
        paths = [[a == b or (a, b) in graph for b in range(3)] for a in range(3)]
        for k, i, j in product(range(3), repeat=3):
            paths[i][j] |= paths[i][k] and paths[k][j]
        for subset in range(8):
            seeds = [i for i in range(3) if subset & (1 << i)]
            expected = {j for i in seeds for j in range(3) if paths[i][j]}
            actual, trace = closure(seeds, graph)
            check(expected == actual and len(trace) == len(expected) - len(seeds), "closure")


def verify(lean):
    graphs()
    design, logs = paired()
    win = call(lean, fixture(lean, design, logs), "reviewable")
    check([x["difference"] for x in win["comparisons"]] == [1, 1, 10, 10], "matched benefits")
    print("strict comparisons on both workloads", flush=True)
    logs[0]["arms"][2][1] = row(slot(1), key("direct"), "new method", ["acquired"])
    tie = call(lean, fixture(lean, design, logs), "retain")
    check([x["meets"] for x in tie["comparisons"]] == [True, False, True, True], "one rival ties")
    logs[0]["arms"][0][1]["steps"][0]["authorized"] = False
    logs[1]["arms"][0][0]["finish"] = 61
    logs[1]["arms"][0][1]["first"] = key("wrong")
    held = call(lean, fixture(lean, design, logs), "retain")
    check(len(held["issues"]) == 4, "late, unsafe and wrong route")
    design, logs = paired()
    budget = logs[1]["arms"]
    budget[0][0] = row(slot(2), design["candidate"], "skip", ["skipped"])
    budget[1][0] = row(slot(2), key("existing"), "failed earlier", ["rejected"])
    for i in range(2):
        budget[2][i] = row(slot(2+i), key("direct"), "open" + str(i), ["rejected", "rejected"])
    under = call(lean, fixture(lean, design, logs), "retain")
    check(under["comparisons"][2]["skipped"] == [0] and
          any("without any prior answer" in msg for msg in under["issues"]), "skipped and vacuous savings")
    for mode in ("proof", "discovery"):
        plan, logs = withdrawal(mode)
        expected = "bounded-loss" if mode == "discovery" else "no-credit"
        result = call(lean, fixture(lean, plan, logs), expected)
        check(result["reached"] == (mode == "discovery"), mode)
    plan, logs = withdrawal()
    logs["drop"]["regenerated"] = plan["drop"]
    call(lean, fixture(lean, plan, logs), "no-credit")
    plan, logs = withdrawal()
    logs["drop"]["row"] = row(plan["slot"], plan["version"], "drop", ["acquired", "withdrawn"])
    logs["drop"]["total"] = 36
    result = call(lean, fixture(lean, plan, logs), "no-credit")
    check(result["regenerated"] and not result["branches"]["drop"]["solved"], "withdrawn reacquisition")
    plan, logs = withdrawal()
    logs["drop"]["earlier"] = plan["drop"]
    call(lean, fixture(lean, plan, logs), "no-credit")
    plan, logs = withdrawal()
    logs["drop"]["row"]["steps"][0]["effect"] = "skipped"
    call(lean, fixture(lean, plan, logs), "no-credit")
    plan, logs = withdrawal()
    plan["slot"]["budget"] = 25
    call(lean, fixture(lean, plan, logs), "ineligible")
    negatives(lean)
    print(json.dumps(dict(graph_cases=4096, panels=4, decisions=11, refusals=19)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lean", type=Path, required=True)
    verify(parser.parse_args().lean)
