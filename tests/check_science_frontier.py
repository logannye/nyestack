"""Run the disclosed interval problem through the public search and method interfaces.

The theorem statements come from the two Lean profiles. Changes of availability are
local test inputs. Search and plan receipts cannot authorize a scientific conclusion.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
REFERENCES = SCRIPTS.parent / "references"
SOURCE = "intervalIntegral.integral_mul_deriv_eq_deriv_mul"
NEAR = SOURCE + "_of_hasDerivWithinAt"
SEGMENT = "NyeStack.WeakPatch.segment"
WINDOW = "NyeStack.WeakPatch.window"
TRANSFER = "NyeStack.AffineTent.critical"
DIRECT = "NyeStack.AffineTent.direct"
RATIO = "NyeStack.TentEnergy.exactEnergy"
BRIDGE = "NyeStack.AffineTent.readback"
ENERGY = "NyeStack.AffineTent.energy"
MASS = "NyeStack.AffineTent.mass"


def check(ok, where):
    if not ok:
        raise ValueError(f"{where}: NYE-CLIENT-01 replay or search mismatch. Restore the ordered premises, "
                         "review both sources and rerun check_science_frontier.py.")


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def key(value):
    return sha256(encode(value)).hexdigest()


def pin(file):
    return sha256(file.read_bytes()).hexdigest()


def call(script, *args, message=None):
    data = b"" if message is None else encode(message) + b"\n"
    run = subprocess.run([sys.executable, "-IB", SCRIPTS / (script + ".py"), *args],
                         input=data, capture_output=True, timeout=420)
    check(run.returncode == 0 and not run.stderr, (script, args[0], run.stderr[:480]))
    return json.loads(run.stdout)


def ref(name):
    return dict(name=name, part="statement")


def identity(name, epoch):
    return key(["reissue", name]) if epoch >= 6 else key(name)


def fixture(provider, tools, epoch, active, selected):
    view = dict(schema="nyestack.method-work/1", run=key("development"), consumer=key("intervals"),
                purpose=key("structural retrieval"), theory=pin(REFERENCES / "lean-environment.json"),
                provider=provider, tools=tools, previous=None)
    reader = key([view[k] for k in ("run", "consumer", "purpose", "theory")])
    profile = dict(observable=key("signed integral"), units=key("unit interval"), assumptions=key("derivative tests"),
                   domain=key("analysis"), direction="exact", error=0)
    # The approval and availability events are synthetic. Preserve each route separately.
    def supplied(name, *needs):
        return dict(reader=reader, body=dict(version=identity(name, epoch), origin=key([provider, name]), answer=key(["body", name]),
                    state="usable" if name in active else ("unknown" if epoch == 1 else "withdrawn"),
                    goal=ref(name), profile=profile,
                    earlier=[identity(n, epoch) for n in needs]))

    evidence = [supplied(ENERGY), supplied(MASS), supplied(RATIO), supplied(BRIDGE, MASS, ENERGY),
                supplied(TRANSFER, BRIDGE, RATIO), supplied(DIRECT, ENERGY)]
    notes = {}
    clients = []
    for name, domains in [(SEGMENT, ["signed intervals", "analysis"]), (TRANSFER, ["numerics", "analysis"])]:
        external = key(["request", name])
        notes[external] = dict(context=key([name, profile]), answer_type=key("theorem"),
                               acceptance=key(["typed use", name]), domains=domains)
        picks = []
        if name == TRANSFER:
            picks = [dict(method=key("selected"), pins=[identity(selected, epoch)], arguments=[], request=key(["use", epoch]))]
        clients.append(dict(external=external, goal=ref(name), profile=profile, choices=picks,
                            attempts=[], budget=30, deadline=50))
    methods = []
    for route, ports in (("composition", [BRIDGE, RATIO]), ("calculation", [ENERGY]), ("selected", [TRANSFER])):
        methods.append(dict(reader=reader, body=dict(version=key(route), record=key([route, provider]),
                            guide="justify-analytic-transforms", state="usable", conclusion=ref(TRANSFER),
                            ports=[ref(v) for v in ports], profile=profile, cost=1)))
    gate = dict(scope=key("private development"), required=["verify-theorem-correspondence"], facts=[],
                task="Check the mathematical interpretation of the observation.")
    view["current"] = dict(head=key(["snapshot", epoch]), acquisition=key(["available", epoch]), epoch=epoch,
                           at=epoch, clients=clients, gate=gate, evidence=evidence, methods=methods)
    library = []
    imports = json.loads((REFERENCES / "advanced-imports.json").read_bytes())
    for row in imports.values():
        for name in row["signatures"]:
            library.append(dict(reader=reader, version=key(["supplier", name]), origin=row["sha256"],
                                pattern=ref(name), premises=[], profile=profile, state="usable", requires=[]))
    dispatch = dict(workers={"local": dict(host="test", slots=1)}, capacity=1, per_host=1, lease_seconds=120,
                    max_attempts=2, credits=160, chunk=16)
    manifest = dict(schema="nyestack.frontier/1", view=view, questions=notes, library=library, dispatch=dispatch)
    return dict(schema="nyestack.lean-frontier/1", operations=["intervalIntegral", WINDOW], external={},
                manifest=manifest)


def load(root, task, previous):
    source = root / "approved"
    source.write_bytes(encode(task))
    result = call("proof_library", "handoff", "--task", source, "--pin", pin(source))["handoff"]
    check(result["authority"] == "none" and result["source"] == pin(source), "handoff")
    payload = root / "manifest"
    payload.write_bytes(encode(result["manifest"]))
    cut = pin(payload)
    check(result["manifest_digest"] == cut, "handoff.manifest")
    args = ["--db", root / "search.db"]
    parent = ["--expect", previous] if previous else []
    status = call("frontier", "load", *args, "--input", payload, "--pin", cut, *parent)
    check(status["cut"] == cut and status["authority"] == "none" and
          status["jobs"] == result["proposal_jobs"], "published requests")
    return [*args, "--cut", cut], status, result


def discover(root, args, status, result):
    cut = status["cut"]
    channel = ["relay", *args[:2], "--worker", "local"]
    for i in range(status["jobs"]):
        intent = key([cut, i])
        (root / "intent").write_text(intent)
        request = call("frontier", "request", "--intent", intent, "--cut", cut)
        ticket = call("frontier", *channel, message=request)
        check(ticket["state"] == "assigned" and not any(part in encode(ticket) for part in
              (b"NyeStack", b"Integral", b"analysis", b"segment", b"readback")), "anonymous work")
        answer = call("frontier", "solve", message=ticket)
        recorded = call("frontier", *channel, message=answer)
        check(recorded["authority"] == "none" and recorded["state"] == "recorded", "worker response")
        if i == 0:
            check(call("frontier", *channel, message=answer) == recorded, "duplicate response")
    check_result = call("frontier", "reconcile", *args)
    check(check_result["state"] == "reproduced" and check_result["attempts"] == status["jobs"]
          and check_result["hits"] == 2, ("recovery and charge", check_result))
    original = key(["supplier", RATIO])
    back = call("frontier", "inspect", *args, "--supplier", original, "--audit")
    check(original in back["sources"], "missing energy identity")
    waiting = next(k for k, g in back["plan"]["groups"].items()
                   if any(u["method"] == key("composition") and u["position"] == 1 for u in g["uses"]))
    exact = call("frontier", "explain", *args, "--target", waiting, "--supplier", original)
    check(exact["state"] == "candidate" and exact["renames"] == [], "ordered energy premise")
    supplier = key(["supplier", SOURCE])
    read = call("frontier", "inspect", *args, "--supplier", supplier, "--audit")
    owner = key(["request", SEGMENT])
    groups = read["plan"]["groups"]
    target = next(k for k, row in groups.items() if any(u["external"] == owner for u in row["uses"]))
    check(supplier in read["sources"] and read["sources"][supplier]["version"] == supplier, "reverse lookup")
    hit = call("frontier", "explain", *args, "--target", target, "--supplier", supplier)
    miss = call("frontier", "explain", *args, "--target", target, "--supplier", key(["supplier", NEAR]))
    ops = result["operations"]
    check(hit["state"] == "candidate" and hit["renames"] == [[ops["intervalIntegral"], ops[WINDOW]]]
          and miss["state"] == "unresolved" and miss["conflict"] == "constant", "endpoint hypothesis")
    return dict(proposed=SOURCE, second=RATIO, mapping=hit["renames"], refused=NEAR, audit=check_result)


def run(root, lean):
    provider = pin(REFERENCES / "capability-index.json")
    tools = {n: pin(lean.with_name(n)) for n in ("lean", "leanchecker")}
    supported = {ENERGY, MASS, BRIDGE, RATIO, TRANSFER, DIRECT}
    without = supported - {RATIO}
    # Losing the chosen premise may leave an equally typed alternative, never silent replacement.
    stages = [(set(), TRANSFER, False, []), (supported, TRANSFER, True, [DIRECT]),
              (without, TRANSFER, False, [DIRECT]), (without, DIRECT, True, []),
              (without - {ENERGY}, DIRECT, False, []), (supported, TRANSFER, True, [DIRECT])]
    previous = None
    trail = []
    for epoch, (eligible, selected, ready, choices) in enumerate(stages, 1):
        task = fixture(provider, tools, epoch, eligible, selected)
        args, status, output = load(root, task, previous)
        previous = status["cut"]
        if epoch == 1:
            discovery = discover(root, args, status, output)
        payload = call("frontier", "view", *args, "--with-parent")
        view = root / "work"
        view.write_bytes(encode(payload))
        replay = call("method_work", "--view", view, "--pin", pin(view), "--lean", lean, "--trusted-local")
        requests = replay["projection"]["clients"]
        options = requests[key(["request", TRANSFER])]["offers"]
        choice = next(o for o in options if o["method"] == key("selected"))
        check(replay["authority"] == "none" and replay["state"] == "proposals-only"
              and replay["verified"]["offers"] >= 3 and choice["ready"] == ready
              and choice["ports"][0]["alternatives"] == [identity(n, epoch) for n in choices]
              and choice["reason"] == ("replay-required" if ready else "premises"), ("selection", epoch))
        check((epoch == 1) == (not replay["wake"]), ("wake", epoch))
        trail.append(dict(cut=previous, selected=selected, ready=ready, alternatives=choices,
                          certificate=replay["verified"]["certificate"]))
    check(call("frontier", "status", "--db", root / "search.db")["cut"] == previous, "restart")
    return dict(provider=provider, scope="development proposals only", discovery=discovery, changes=trail)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        print(encode(run(Path(tmp).resolve(), args.lean)).decode())


if __name__ == "__main__":
    main()
