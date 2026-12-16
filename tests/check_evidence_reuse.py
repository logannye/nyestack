"""Replay two tasks and let a fresh process consume the new theorem without producer scratch files."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/engineering-mode/scripts/knowledge.py"
PLANNER = ROOT / "skills/plan-proof-reductions/scripts/plan.py"
EX = ROOT / "examples/verification/knowledge"
BASE = ROOT / "skills/verify-contracts/references/lean/Reserve.lean"
BATCH = ROOT / "examples/verification/formal/Batch.lean"
PIN = "eed34fa396a18d57de0fffcda99887b5936fbb32a4a91ecaa390f18249b3d511"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write(path, data):
    path.write_text(json.dumps(data, sort_keys=True))
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(root, script, *args, fail=None):
    proc = subprocess.run([sys.executable, "-IB", script, *args], cwd=root,
                          text=True, capture_output=True, timeout=180)
    if fail:
        require(proc.returncode == 2 and fail in proc.stderr and "Traceback" not in proc.stderr,
                f"Expected hold for {fail}. {proc.stderr[:500]}")
        return None
    require(proc.returncode == 0, proc.stderr[:1600])
    return json.loads(proc.stdout)


def check(lean):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        store = root / "private"
        replay = ["--lean", lean, "--trusted-local"]

        def cli(command, *args, fail=None):
            flags = ["--store", store]
            if command in ("admit", "use", "withdraw", "backup"):
                token = run(root, SCRIPT, "status", *flags)["token"]
                flags += ["--expect", token]
            if command in ("admit", "use", "replay"):
                flags += replay
            return run(root, SCRIPT, command, *flags, *args, fail=fail)

        def admit(goal, source, task, attempt, fail=None):
            return cli("admit", "--goal", goal, "--route", "direct", "--task", task, "--run", attempt,
                       "--file", f"source={source}", "--file", f"target={EX / (goal + '-target.json')}", fail=fail)

        receipt = cli("init", "--policy", EX / "policy.json", "--expect-policy", PIN)
        planner = [EX / "plan.json", "--store", store, "--expect-policy", receipt["policy"]]
        admit("batch", BATCH, "consumer", "early", "missing verified prerequisite")
        source = root / "single.lean"
        source.write_bytes(BASE.read_bytes())
        one = admit("single", source, "producer", "one")
        source.unlink()
        neg = cli("admit", "--goal", "strict", "--route", "direct", "--task", "producer", "--run", "two",
                  "--file", f"witness={EX / 'witness.json'}")
        require(neg["result"]["strict"] is None and neg["result"]["expected"] == 0, "lost the strict counterexample")
        ready = run(root, PLANNER, *planner)
        require(ready["jobs"][0]["premises"] == {"single": one["evidence"]}, "scheduler lost the premise")
        bad = root / "bad.json"
        write(bad, [dict(ready["candidates"]["single"], evidence="f" * 64)])
        run(root, PLANNER, *planner, "--records", bad, fail="unresolved evidence")
        two = admit("batch", BATCH, "consumer", "three")
        require(two["using"] == {"single": one["evidence"]} and
                "reserve_exact" in two["result"]["dependency_closure"], "compiled consumer omitted its real premise")
        other = root / "unrelated"
        other.write_bytes(b"an unrelated edit")
        require(run(root, PLANNER, *planner)["state"] == "review", "unrelated change invalidated the proof")
        fresh = root / "reader"
        fresh.mkdir()
        matches = run(fresh, SCRIPT, "find", "--store", store, "--text", "batch", "--goal", "batch")["matches"]
        require(len(matches) == 1 and matches[0]["match"] == "exact", "new consumer failed to identify the proof")
        witness = run(fresh, SCRIPT, "find", "--store", store, "--kind", "counterexample")["matches"]
        require([item["evidence"] for item in witness] == [neg["evidence"]], "lost the negative result")
        request = {"version": 1, "request": "new-use", "task": "independent", "goal": "batch",
                   "claim": matches[0]["claim"], "purpose": "premise", "target": "batch-port",
                   "stage": "integration", "generation": 1, "policy": receipt["policy"],
                   "plan_sha256": ready["plan_sha256"]}
        name = fresh / "use.json"
        decision = run(fresh, SCRIPT, "use", "--store", store, "--request", name,
                       "--expect-request", write(name, request), "--expect", two["token"], *replay)
        require(set(decision["record"]["support"]) == {one["evidence"], two["evidence"]},
                "the decision did not bind the complete route")
        adapter = SCRIPT.with_name("reservations.py")
        port = ["--goal", "port", "--route", "direct", "--task", "independent"]
        deployed = cli("admit", *port, "--run", "port", "--file", f"adapter={adapter}")
        require(deployed["using"] == {"batch": two["evidence"]} and deployed["result"]["comparisons"] == 25209,
                "missing adapter support or incomplete boundary coverage")
        changed_port = root / "split.py"
        changed_port.write_text(adapter.read_text().replace('db.execute("BEGIN IMMEDIATE")', 'pass'))
        cli("admit", *port, "--run", "split", "--file", f"adapter={changed_port}", fail="restore each pinned")
        withdrawn = cli("withdraw", "--selector", "evidence:" + deployed["evidence"], "--reason", "Retired port")
        require(withdrawn["goals"] == ["port"] and not withdrawn["uses"], "port-only change invalidated pure proofs")
        cli("replay", "--evidence", two["evidence"])
        fresh_port = cli("admit", *port, "--run", "port-repair", "--file", f"adapter={adapter}")
        require(fresh_port["evidence"] != deployed["evidence"], "retired adapter observation reused")
        source.write_text(BASE.read_text().split("  unfold reserve")[0] +
                          "  by_cases fits : requested ≤ free\n  · simp [reserve, fits]\n    omega\n  · simp [reserve, fits]\n")
        alt = admit("single", source, "alternative", "four")
        require(alt["claim"] == one["claim"] and alt["files"]["source"] != one["files"]["source"],
                "the proof and its statement need separate identities")
        changed = root / "changed.lean"
        changed.write_text(BASE.read_text().replace(
            "if requested ≤ free then", "if (requested ≤ free ∧ True) then"))
        admit("single", changed, "alternate", "bad", "protected statement")
        selector = "artifact:" + one["files"]["source"]
        impact = cli("impact", "--selector", selector)
        require(impact["goals"] == ["batch", "port", "single"] and list(impact["uses"]) == [decision["use"]],
                "incorrect reverse dependencies")
        revoked = cli("withdraw", "--selector", selector, "--reason", "Recheck the original implementation")
        require(revoked["alternatives"] == {"single": [alt["evidence"]], "batch": [], "port": []},
                "withdrawal did not preserve the other proof")
        cli("replay", "--evidence", two["evidence"], fail="withdrawn")
        cli("replay", "--evidence", alt["evidence"])
        cli("replay", "--evidence", neg["evidence"])
        require(run(root, PLANNER, *planner)["jobs"][0]["node"] == "batch", "join should reopen")
        require(cli("history")["decisions"][0]["open_support"], "prior uses must remain historical")
        print("Recovered a proof and counterexample, checked Batch.exact, held a changed definition and retained the alternative.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True, type=Path)
    check(parser.parse_args().lean.resolve(strict=True))
