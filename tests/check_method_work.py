"""Exercise work proposals, typed substitutions, exact selected versions and the formal decision procedure."""

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))

from engine_io import Inputs, Refusal, encode, key, sha, tools  # noqa: E402
import method_work as work  # noqa: E402


def check(ok, field):
    if not ok:
        raise ValueError(f"{field}: expected work decision missing. Check scope, evidence and costs, then rerun.")


def fixture(lean):
    profile = dict(observable=key("future"), units=key("ticks"), assumptions=key("finite"),
                   domain=key("trees"), direction="forward", error=0)
    spec = dict(schema=work.SCHEMA, provider=work.provider(work.SKILLS)["provider"],
                run=key("one"), consumer=key("here"), purpose=key("plan"), theory=key("trees"),
                tools=tools(lean, Inputs()), signature=[dict(args=a, result=t) for t, a in [
                    (0, []), (0, []), (1, [0, 0]), (1, [0]), (0, [0]), (1, [])]])
    reader = key([spec[n] for n in ("run", "consumer", "purpose", "theory")])

    def wrap(value):
        return dict(reader=reader, body=value)

    def fact(name, earlier):
        return wrap(dict(version=key(name), origin=key([name]), state="usable", profile=profile,
                         goal=[3, [4, [0]]], answer=key("data-" + name), earlier=earlier))

    x = dict(variable=5, sort=0)
    law = dict(version=key("law"), record=key("record"), guide="compose-guarantees",
               state="usable", conclusion=[2, x, x], ports=[[3, x], [3, x]], profile=profile, cost=3)

    def client(name):
        return dict(external=key(name), goal=[2, [4, [0]], [4, [0]]], profile=profile,
                    attempts=[dict(id=key([name, 1]), cost=2, outcome="failed")],
                    choices=[dict(method=key("law"), request=key(name + "-target"),
                                  pins=[key("original"), key("original")], arguments=[])],
                    deadline=20, budget=5)

    gate = dict(scope=key("protected"), required=["assess-impact"], task="Apply the requested method.", facts=[])
    hidden = dict(reader=key("unrelated"), body={"unknown": "private"})
    old = dict(head=key("first"), acquisition=key("a"), epoch=2, at=8, gate=gate,
               clients=[client("A"), client("B")], methods=[wrap(law), hidden],
               evidence=[fact("base", []), fact("original", [key("base")]), hidden])
    spec["previous"] = old
    new = deepcopy(old)
    new.update(head=key("later"), acquisition=key("b"), epoch=3, at=10)
    new["gate"]["required"].append("maintain-proofs")
    new["evidence"][0]["body"]["state"] = "withdrawn"
    new["evidence"].append(fact("other", []))
    new["clients"][1]["choices"][0]["pins"] = [key("other"), key("other")]
    new["methods"].append(wrap(dict(law, version=key("future"), record=key("variant"), ports=[], cost=4)))
    spec["current"] = new
    return json.loads(encode(spec))


def cli(data, lean, script=SCRIPTS / "method_work.py"):
    with TemporaryDirectory() as tmp:
        path = Path(tmp).resolve() / "view"
        path.write_bytes(encode(data))
        args = [sys.executable, "-IB", script, "--view", path, "--pin", sha(path.read_bytes()),
                "--trusted-local", "--lean", lean]
        p = subprocess.run(args, cwd=path.parent, env={**os.environ, "LEAN_NUM_THREADS": "1"},
                           capture_output=True, timeout=420)
        check(not p.returncode and not p.stderr, f"public CLI {p.stderr[:540]!r}")
        return json.loads(p.stdout)


def find(result, client="A", method="law"):
    return next(row for row in result["clients"][key(client)]["offers"] if row["method"] == key(method))


def failure(spec, path, value, field):
    data = deepcopy(spec)
    row = data["current"]
    for k in path[:-1]:
        row = row[k]
    row[path[-1]] = value
    try:
        work.prepare(data)
    except Refusal as exc:
        check(exc.field.startswith(field), f"expected {field}, got {exc.field}")
        return
    check(False, f"missed {field}")


def verify(lean):
    spec = fixture(lean)
    observed = cli(spec, lean)
    q = observed["projection"]
    a, b = find(q), find(q, "B")
    check(observed["verified"]["offers"] == 6 and observed["authority"] == "none", "certificate")
    check(not a["ready"] and a["reason"] == "premises" and all(
        p["state"] == "reopen" and p["alternatives"] == [key("other")] for p in a["ports"]), "retired")
    check(b["ready"] and b["reason"] == "replay-required" and b["spent"] == 2, "replacement")
    check(a["arguments"] == [dict(variable=5, value=[4, [0]])] and len(a["ports"]) == 2, "subst")
    check(find(q, "B", "future")["reason"] == "budget", "cost")
    check(set(q["required"]) <= set(b["required"]) and "assess-impact" in q["required"] and
          "maintain-proofs" in q["required"] and "compose-guarantees" in b["required"], "gate")
    check(len(q["links"]) == 1 and [e["position"] for e in next(iter(q["links"].values()))] == [0, 1, 0, 1],
          "all clients and repeated ports")
    check(len(observed["wake"]) == 2 and all("requirements" in w["cause"] for w in observed["wake"]), "wake")
    without_hidden = deepcopy(spec)
    for snap in ("previous", "current"):
        for name in ("methods", "evidence"):
            del without_hidden[snap][name][1 if name == "methods" else 2]
    projected, alerts, proof = work.prepare(without_hidden)
    check((projected, alerts) == (q, observed["wake"]) and
          sha(("\n".join(proof.lines) + "\n").encode()) == observed["verified"]["certificate"], "privacy")
    client = ["clients", 0]
    failure(spec, client + ["attempts"], [], "clients.attempts")
    failure(spec, client + ["goal"], [2, [0], [5]], "clients[0].goal")
    failure(spec, client + ["goal"], [2, [0]], "clients[0].goal")
    failure(spec, client + ["deadline"], True, "clients[0].deadline")
    failure(spec, client + ["choices", 0, "pins"], [None], "choices")
    failure(spec, client + ["choices", 0, "arguments"], [dict(variable=5, value=[5])], "choices")
    failure(spec, ["evidence", 0, "body", "earlier"], [key("original")], "evidence[0]")
    failure(spec, ["methods", 0, "body", "record"], key("alias"), "version")
    failure(spec, ["methods", 0, "body", "profile", "units"], "", "methods[0]")
    failure(spec, ["epoch"], 1, "previous")
    failure(spec, ["clients"], spec["current"]["clients"][:1], "clients")
    isolated = deepcopy(spec)
    isolated["previous"] = None
    current = isolated["current"]
    current["clients"][0]["goal"] = [2, [4, [0]], [4, [1]]]
    current["clients"][1]["deadline"] = current["at"]
    projected = work.prepare(isolated)[0]
    check(find(projected)["reason"] == "shape-or-shared-witness" and
          find(projected, "B")["reason"] == "deadline", "mismatch and expiry")
    current["clients"][0]["profile"] = dict(current["clients"][0]["profile"], direction="reverse")
    check(find(work.prepare(isolated)[0])["reason"] == "different-receiver-contract", "wrong direction")
    # Deliberately contradict the last formal decision. A checker that ignores its payload must fail this test.
    pos = next(i for i, s in enumerate(proof.lines) if s.startswith("example : ready "))
    proof.lines[pos] = proof.lines[pos].replace("true", "false")
    try:
        proof.check(lean, Inputs(), spec["tools"])
    except Refusal as exc:
        check(exc.field == "Offers", "wrong failure in mutation")
    else:
        check(False, "mutated receipt")
    print(json.dumps(dict(clients=2, offers=6, rejected=11, mutation="rejected", authority=observed["authority"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lean", required=True, type=Path)
    verify(parser.parse_args().lean)
