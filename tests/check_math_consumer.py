"""Check two independent upper proofs, the necessary lower witness and an importing consequence."""

import argparse
from pathlib import Path
from runpy import run_path
import tempfile


R = run_path(str(Path(__file__).with_name("check_evidence_reuse.py")))
ROOT, SCRIPT, PLANNER = R["ROOT"], R["SCRIPT"], R["PLANNER"]
EX = R["EX"] / "ramsey"
BASE = ROOT / "skills/lift-computational-certificates/references/Ramsey33.lean"
COUNT = ROOT / "examples/verification/formal/RamseyCounting.lean"
LARGE = COUNT.with_name("RamseyLarge.lean")
PIN = "10f599339c515bf1ccaa4c1a2773920133d11c089174d5d482e3850805571e2a"
run, require = R["run"], R["require"]


def check(lean):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        store = root / "research"
        db = ["--store", store]
        first = run(root, SCRIPT, "init", *db, "--policy", EX / "policy.json", "--expect-policy", PIN)

        def write(op, *args, fail=None):
            token = run(root, SCRIPT, "status", *db)["token"]
            flags = ["--trusted-local", "--lean", lean] if op in ("admit", "use") else []
            return run(root, SCRIPT, op, *db, "--expect", token, *flags, *args, fail=fail)

        def admit(goal, path, item, fail=None):
            return write("admit", "--task", "all-orders" if goal == "orders" else "threshold",
                         "--run", item, "--route", "prove", "--goal", goal, "--file", f"source={path}",
                         "--file", f"target={EX / (goal + '.json')}", fail=fail)

        def plan():
            return run(root, PLANNER, EX / "plan.json", *db, "--expect-policy", first["policy"])

        require(plan()["jobs"][0]["node"] == "small", "the first job must establish the lower bound")
        admit("threshold", COUNT, "missing", "missing verified prerequisite")
        small = admit("small", BASE, "lower")
        short = root / "Fan.lean"
        text = COUNT.read_text()
        start = text.index("theorem upper")
        end = text.index("theorem threshold")
        short.write_text(text[:start] + "theorem upper : Forces 6 := _root_.upper\n\n" + text[end:])
        for i, (changed, proof) in enumerate((("¬ Forces 5", "lower 5 (by decide)"),
                                               ("RepeatedAllowed 5", "separates.1"))):
            bad = root / "Weaker.lean"
            bad.write_text(short.read_text().replace("threshold : Forces 6", "threshold : " + changed)
                           .replace("⟨upper, lower⟩", f"⟨{proof}, lower⟩"))
            admit("threshold", bad, f"weak-{i}", "protected statement")
        fan = admit("threshold", short, "fan")
        count = admit("threshold", COUNT, "count")
        require(fan["claim"] == count["claim"] and fan["files"]["source"] != count["files"]["source"],
                "equivalent proofs must have the same goal and distinct artifacts")
        for obs, uses_fan in ((fan, True), (count, False)):
            closure = obs["result"]["dependency_closure"]
            require("lower" in closure and "Counting.upper" in closure and ("upper" in closure) == uses_fan,
                    "wrong proof dependency closure")
            require(obs["using"] == {"small": small["evidence"]}, "missing lower witness")
        orders = admit("orders", LARGE, "second-study")
        require(orders["using"] == {"threshold": count["evidence"]}, "consumer imported the wrong proof")
        report = plan()
        require(report["state"] == "review" and report["candidates"]["threshold"]["evidence"] == count["evidence"],
                "planner lost a complete checked route when two proofs were available")
        request = {"version": 1, "request": "apply", "task": "independent", "goal": "orders",
                   "claim": orders["claim"], "purpose": "premise", "target": "graph:all-orders",
                   "stage": "review", "generation": 1, "policy": first["policy"], "plan_sha256": report["plan_sha256"]}
        path = root / "use.json"
        use = write("use", "--request", path, "--expect-request", R["write"](path, request))
        require(len(use["record"]["support"]) == 3, "must include both imported proofs and the new consequence")
        result = write("withdraw", "--selector", "evidence:" + count["evidence"], "--reason", "Recheck counting")
        require(result["alternatives"] == {"orders": [], "threshold": [fan["evidence"]]} and
                list(result["uses"]) == [use["use"]], "incorrect alternative or affected set")
        require(plan()["jobs"][0]["node"] == "orders", "an alternate proof cannot silently replace an exact import")
        admit("threshold", COUNT, "independent-recheck")
        admit("orders", LARGE, "repeat")
        require(plan()["state"] == "review", "restoring the exact premises should recover the dependent job")
        print("Replayed both Ramsey bounds and independent upper proofs, imported the result for all orders and recovered.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True, type=Path)
    check(parser.parse_args().lean.resolve(strict=True))
