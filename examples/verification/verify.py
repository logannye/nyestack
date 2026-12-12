"""Replay the saved controls from the design bundle and report discrepancies on the executing host."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def execute(directory, arguments):
    proc = subprocess.run([sys.executable, "-B", *arguments], cwd=ROOT / directory,
                          capture_output=True, timeout=120)
    if proc.returncode:
        sys.stderr.buffer.write(proc.stdout + proc.stderr)
        raise SystemExit(f"{directory}: python3 -B {' '.join(arguments)} failed with exit {proc.returncode}")
    return proc.stdout


def compare(directory, script, filename, ignore=()):
    actual = json.loads(execute(directory, [script]))
    expected = json.loads((ROOT / directory / filename).read_text())
    for key in ignore:
        actual.pop(key, None)
        expected.pop(key, None)
    if actual != expected:
        raise ValueError(f"{directory}/{filename}: replay disagrees with the saved observations")


def check_runtime(receipt, revision, actions, baseline):
    if receipt.get("status") != "passed" or receipt.get("producer_revision") != revision:
        raise ValueError(f"runtime: missing passing observation for checkout {revision}; rerun runtime/replay.py")
    ids = [item["id"] for item in actions]
    observed = receipt.get("entries_observed")
    recheck = "Check runtime/feature-map.json against the public CLI and rerun python3 -B examples/verification/verify.py"
    if not isinstance(observed, dict):
        raise ValueError(f"runtime: missing entries_observed, cannot verify command coverage. {recheck}")
    if len(set(ids)) != len(ids) or observed.keys() != set(ids) or receipt.get("map_actions_observed") != ids:
        raise ValueError(f"runtime: action coverage mismatch. Mapped {ids}, exercised {receipt.get('map_actions_observed')}, "
                         f"unmatched entries {sorted(observed.keys() ^ set(ids))}. {recheck}")
    for item in actions:
        action = item["id"]
        if not item.get("entry") or observed[action] != item["entry"]:
            raise ValueError(f"runtime: {action} route mismatch. Expected {item.get('entry')}, "
                             f"observed {observed[action]}. {recheck}")
    if receipt.get("finding") != baseline["finding"]:
        raise ValueError("runtime: the expected lint diagnostic is missing")
    faulty, fixed = receipt["faulty"], receipt["fixed"]
    protected = fixed["protected_receipt"]
    if (not faulty.get("protected_gate_rejected") or not faulty.get("protected_gate_still_rejected_after_unstaged_fix")
            or faulty["blob"] != baseline["faulty"]["blob"] or fixed["blob"] != baseline["fixed"]["blob"]
            or fixed["head"] == faulty["head"] or fixed["tree"] == faulty["tree"]
            or (protected["head"], protected["candidate_tree"]) != (fixed["head"], fixed["tree"])
            or protected["observations"] != baseline["fixed"]["protected_receipt"]["observations"]):
        raise ValueError("runtime: submitted Git object, lint readback, or protected scope differs from the expected repair")
    controls = receipt["controls"]
    if (controls.get("empty_success_rejected_by_observer") is not True
            or controls.get("success_for_a_different_candidate_rejected") is not True
            or not controls.get("identical_tree_new_head_rejected")
            or controls["identical_tree_new_head_rejected"] == fixed["head"]):
        raise ValueError("runtime: one of the no-op or stale-receipt controls failed")


def main():
    for directory, arguments in (("planner", ["-m", "unittest", "-q", "test_plan.py"]),
                                 ("capacity", ["-m", "unittest", "-q", "test_capacity.py"]),
                                 (".", ["-m", "unittest", "-q", "test_observer.py"])):
        execute(directory, arguments)
    expected = (ROOT / "capacity/workload.sha256").read_text().split()[0]
    if hashlib.sha256((ROOT / "capacity/workload.json").read_bytes()).hexdigest() != expected:
        raise ValueError("frozen capacity workload digest changed")
    for directory, script, filename, ignore in [
        ("planner", "plan.py", "results.json", ()), ("model", "check.py", "results.json", ()),
        ("model", "storage_replay.py", "storage-results.json", ("sqlite_version",)),
        ("model", "plan_epoch.py", "plan-epoch-results.json", ("sqlite_version",)),
        ("capacity", "simulate.py", "results.json", ()), ("rosalind", "replay.py", "replay.json", ())]:
        compare(directory, script, filename, ignore)
        print(f"PASS {directory}/{filename}")
    receipt = json.loads(execute("runtime", ["replay.py", str(ROOT.parents[1])]))
    mapped = json.loads((ROOT / "runtime/feature-map.json").read_text())
    revision = subprocess.check_output(["git", "-C", ROOT.parents[1], "rev-parse", "HEAD"], text=True).strip()
    baseline = json.loads((ROOT / "runtime/results.json").read_text())
    check_runtime(receipt, revision, mapped["actions"], baseline)
    print(f"PASS runtime CLI on {receipt['producer_revision']} ({len(mapped['actions'])} actions)")
    print("PASS planner, capacity and runtime observer unit suites. Host-dependent timing is intentionally excluded.")


if __name__ == "__main__":
    main()
