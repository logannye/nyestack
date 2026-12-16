"""Keep the checked lease counterexample alongside the positive bounded result in a fresh controller."""

import argparse
import json
from pathlib import Path
from runpy import run_path
import tempfile


R = run_path(str(Path(__file__).with_name("check_evidence_reuse.py")))
ROOT, SCRIPT, run, require = R["ROOT"], R["SCRIPT"], R["run"], R["require"]
K = run_path(str(SCRIPT))
S = K["S"]
TARGETS = ROOT / "skills/engineering-mode/references/formal-targets.json"


def exercise(lean, jar):
    targets = json.loads(TARGETS.read_bytes())["runs"]
    goals, sources = {}, {}
    for name, kind, config in (("lease", "finite", "Fenced"), ("stale", "counterexample", "Unfenced")):
        path = f"skills/verify-protocol/references/tlc/{config}.cfg"
        entry = targets[path]
        files = {"config": (ROOT / path).read_bytes(), "model": (ROOT / entry["model"]).read_bytes(),
                 "target": S["encode"](entry)}
        sources[name] = files
        pins = {k: S["sha"](v) for k, v in files.items()}
        claim = {"kind": kind, "discipline": "leases", "scope": "One grant and a single replacement",
                 "statement": "The configured FreshAtCommit outcome is " + str(entry["outcome"]),
                 "subject_sha256": pins["target"], "context_sha256": pins["model"], "units": "states",
                 "assumptions": ["Pinned TLC and Java 21"], "variables": ["grant", "current", "write"]}
        rule = {"method": "model", "params": {"configuration": path}, "pins": pins,
                "needs": {}, "issuer": "controller"}
        goals[name] = {"claim": claim, "routes": {"model": rule}}
    policy = {"version": 1, "project": "leases", "goals": goals, "conflicts": [], "reviewers": {}}
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        db = ["--store", tmp / "ledger"]
        source = tmp / "policy"
        args = ["--lean", lean, "--jar", jar, "--trusted-local"]
        status = run(tmp, SCRIPT, "init", *db, "--policy", source, "--expect-policy", R["write"](source, policy))
        for name, expected in (("lease", 5), ("stale", "stale-lease")):
            pack = []
            for k, data in sources[name].items():
                target = tmp / k
                target.write_bytes(data)
                pack.extend(["--file", f"{k}={target}"])
            record = run(tmp, SCRIPT, "admit", *db, *args, "--expect", status["token"], "--task", "source",
                         "--run", name, "--goal", name, "--route", "model", *pack)
            require(record["result"]["outcome"] == expected, "the model outcome changed")
            item = {"version": 1, "request": "consume-" + name, "task": "reader", "goal": name,
                    "claim": record["claim"], "purpose": "premise", "target": "publication", "stage": "review",
                    "generation": 1, "policy": status["policy"], "plan_sha256": S["sha"](b"lease decision")}
            path = tmp / "use"
            input_args = [*db, *args, "--expect", record["token"], "--request", path]
            run(tmp, SCRIPT, "use", *input_args, "--expect-request", R["write"](path, item), fail="supports only")
            item["purpose"] = "bounded" if name == "lease" else "refutation"
            status = run(tmp, SCRIPT, "use", *input_args, "--expect-request", R["write"](path, item))
            require(status["record"]["evidence"] == record["evidence"], "selected an unrelated model run")
        print("Checked the five reachable states, the stale lease witness and the two distinct consumer purposes.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lean", type=Path, required=True)
    p.add_argument("--jar", type=Path, required=True)
    opts = p.parse_args()
    exercise(opts.lean.resolve(), opts.jar.resolve())
