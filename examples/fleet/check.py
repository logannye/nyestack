"""Replay the public failure-partition and workspace examples without touching user services."""

import itertools
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def run(script, *args, expected_code=0):
    """Require the expected process outcome before accepting the fixture's JSON evidence."""
    result = subprocess.run(
        [sys.executable, "-B", str(script), *args],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != expected_code:
        raise RuntimeError(
            f"{script.name} returned {result.returncode} for {args}: {result.stderr}"
        )
    return json.loads(result.stdout)


def check_partition():
    """Try each of the 16 mixtures and distinguish a standalone fault from an interacting pair."""
    folder = HERE / "partition-failures"
    oracle = json.loads((folder / "report_contract.json").read_text())[
        "accepted_report"
    ]
    components = ("directory", "lookup", "duration", "render")
    for size in range(len(components) + 1):
        for subset in itertools.combinations(components, size):
            mode = "all" if size == len(components) else ",".join(subset) or "none"
            expected = dict(oracle)
            if "duration" in subset:
                expected.update(duration_ms=1000, over_budget=False)
            if {"directory", "lookup"} <= set(subset):
                expected["owners"] = [None, None]
            changes = {k: [oracle[k], v] for k, v in expected.items() if v != oracle[k]}
            observed = run(
                folder / "run.py", "--candidate", mode, expected_code=int(bool(changes))
            )
            if observed != {
                "candidate": sorted(subset),
                "observed": expected,
                "mismatches": changes,
            }:
                raise RuntimeError(f"Unexpected result for {mode}: {observed}")
    print(
        "16 partition configurations reproduced the reference and the two failure modes."
    )


def check_workspaces():
    """Require the expected stale callback and distinguish reconciled work from an unknown outcome."""
    observed = run(HERE / "isolate-workspaces/replay.py")
    # The receipt's spelling is opaque. The replay independently checks it matches the destination.
    if (
        len(observed) != 4
        or not isinstance(observed[2].get("accepted"), str)
        or not observed[2]["accepted"]
    ):
        raise RuntimeError(
            "The replacement worker failed to record a recovered receipt"
        )
    expected = [
        {"adapter": "ash", "late_callback": "delivered", "sink_effects": 3},
        {"adapter": "birch", "late_callback": "discarded", "sink_effects": 2},
        {
            "lookup": "available",
            "original_send_calls": 1,
            "accepted": observed[2]["accepted"],
        },
        {"lookup": "unavailable", "original_send_calls": 1, "accepted": None},
    ]
    if observed != expected:
        raise RuntimeError(f"Unexpected workspace or recovery outcomes: {observed}")
    print(
        "Both queue adapters and both interrupted-worker outcomes matched the public controls."
    )


if __name__ == "__main__":
    check_partition()
    check_workspaces()
