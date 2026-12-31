"""Cold public journeys for discovery. Run only on reviewed sources with a pinned distribution."""

import argparse
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/engineering-mode/scripts"))

import discovery
import discovery_lattice as lattice
import discovery_lean as lean
import discovery_procedure as procedure
import discovery_render as render
import discovery_search as search
import discovery_transfer as transfer
from engine_io import key, sha
import proof_optional


def need(condition, path, repair):
    if not condition:
        raise ValueError(f"{path}: NYE-DISCOVERY-CHECK-01 uncertified. {repair} Rerun check_discovery.py.")


def verified(q, result):
    trace = result["trace"]
    receipt = result["receipt"]
    need(receipt and trace["status"] == "candidate" and trace["proof"] == receipt["proof"]
         and search.inspect(trace, q) == result["summary"] and receipt["request"] == key(q)
         and receipt["approval"] == search.plan(q)["approval"], "result",
         "Inspect the branch log, budget and cold receipt for the same request.")
    target, use, _ = lean.sources(q, trace["proof"])
    modules = receipt["modules"]
    for name, source in [(p["module"], p["source"]) for p in q["providers"]] + [("NyProof", target), ("NyUse", use)]:
        observed = modules[name]
        need(observed["source"] == sha(source.encode()) and observed["kernel"] == name
             and all(set(row["axioms"]) <= {"propext", "Classical.choice", "Quot.sound"}
                     for row in observed["exports"].values()), name,
             "Restore exact sources, replay each module and audit every exported dependency.")
    need("nyAnswer" in modules["NyUse"]["values"]["nyReceived"]
         and set(q["requires"]) <= set(receipt["dependencies"])
         and receipt["refusal"]["kind"] == "type_mismatch"
         and not any(v["grants_reuse"] for v in [result, receipt, result["summary"]]), "receiver",
         "Apply the answer, reject the changed target and keep admission separate.")
    return receipt


def check(q, env):
    result = lean.run(q, search.plan(q)["approval"], env)
    verified(q, result)
    return result


def check_return(env):
    case = transfer.example()
    plan = transfer.plan(case)
    q = plan["proposal"]["request"]
    result = transfer.apply(case, plan["approval"], env)
    receipt = verified(q, result["observation"])
    need(result["binding"]["receipt"] == key(receipt) and result["binding"]["head"] == case["head"]
         and "continuePath" in receipt["dependencies"], "transfer",
         "Bind the cut and the real new supplier to the returned proof.")
    owners = dict(q["owners"], continuePath="Journey")
    changed = dict(q, owners=owners)
    try:
        lean.cold(changed, receipt["proof"], search.plan(changed)["approval"], env)
    except ValueError as error:
        if "Restore the actual owner" in str(error):
            return
        raise
    need(False, "owner", "Refuse a valid term assigned to the wrong provider.")


def check_procedure(env):
    result = procedure.run(procedure.example())
    table = result["table"]
    need({r["output"] for r in table} == {True, False}, "table",
         "Keep both acceptance and refusal evaluations.")
    q = result["request"]
    check(q, env)
    with tempfile.TemporaryDirectory(prefix="chain-") as directory:
        reader = proof_optional.Reader(Path(directory), env.lean)
        source = q["providers"][0]["source"].encode()
        need(sha(source) == procedure.IMPLEMENTATION, "procedure", "Restore the verified checker.")
        reader.module(procedure.MODULE, source)
        text = "import " + procedure.MODULE + "\n" + "".join("#eval " + x["call"] + "\n" for x in table)
        Path(directory, "Compute.lean").write_text(text, encoding="utf-8")
        expected = "".join(str(x["output"]).lower() + "\n" for x in table)
        reader.invoke("Compute", env.lean, *lean.OPTIONS, "Compute.lean", expected=expected.encode())


def check_bundled(binary):
    with lean.Environment(binary) as env:
        q = search.example()
        first = check(q, env)
        replay = discovery.compare_replay(q, first, check(q, env))
        need(first["summary"]["first_blocked"] and replay["previous"] == key(first), "trace",
             "Recover the blocked step and reproduce the answer with both cost records.")
        q.update(target="(I : Type) (P : I → Type) (F : (i : I) → P i → Prop) "
                        "(i : I) (x : P i) (h : F i x) : ∃ p : Sigma P, F p.1 p.2",
                 rules=[], requires=[])
        context = q["target"].split(" : ∃")[0]
        q["receiver"] = dict(target=context + " : (∃ p : Sigma P, F p.1 p.2) ∧ F i x",
                             term="⟨nyAnswer I P F i x h, h⟩",
                             reject=context + " : (∀ p : Sigma P, F p.1 p.2) ∧ F i x")
        check(q, env)
        check_return(env)
        for make in (render.example, render.balance_example, render.false_example):
            output = render.run(make())
            if output["request"]:
                check(output["request"], env)
            need(output["refutations"], "refutations", "Retain the weakened or false control.")
            for row in output["refutations"]:
                check(row["request"], env)
        check_procedure(env)
    print("Verified bundled proofs, refusals, replay, transfer and separate chain evaluations.")


def check_math(binary, root, objects):
    with lean.Environment(binary, root, objects) as env:
        result = check(lattice.example(), env)
        deps = result["receipt"]["dependencies"]
        need({"NyeStack.Discovery.feasible_iff", "NyeStack.Discovery.fits_iff"} <= set(deps),
             "lattice", "Use the abstract characterization in the fixed point instance.")
    print("Verified the optional lattice law and receiving application.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True, type=Path)
    check_bundled(parser.parse_args().lean)
