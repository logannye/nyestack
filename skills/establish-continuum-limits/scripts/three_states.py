"""Compare two families of diagonal quantum states using three installed checkers."""

from fractions import Fraction as Q
import json
from pathlib import Path
import subprocess
import sys


SKILLS = Path(__file__).resolve().parents[2]
HALF = Q(1, 2)


def run(name, tool, data):
    script = SKILLS / name / "scripts" / (tool + ".py")
    if not script.is_file():
        raise ValueError(f"Missing {script}. Install all three skills together and rerun three_states.py.")
    p = subprocess.run([sys.executable, "-IB", script, "-"], timeout=20, capture_output=True,
                       text=True, input=json.dumps(data))
    if p.returncode:
        raise ValueError(f"Check {script} with the bundled example. {p.stderr.strip()}")
    return json.loads(p.stdout)


def distance(left, right):
    for state in (left, right):
        if len(state) != 3 or min(state) < 0 or sum(state) != 1:
            raise ValueError(f"Invalid diagonal state {state}. Check the invariant box and normalization.")
    return sum(abs(a - b) for a, b in zip(left, right)) * HALF


def compare():
    flow = run("control-renormalization-flows", "flow", {
        "radii": ["1/2"], "map": [[{"coefficient": "1/4", "powers": [0]},
                                    {"coefficient": "1/4", "powers": [2]}]]})
    if not flow["exact_convergence"] or flow["q"] != "1/4" or flow["defect_norm"] != "0":
        raise ValueError("Check the exact map and its gain against Flow.increments before using the tail.")
    a, b = (1, 0, 0), (HALF, HALF, 0)
    x = Q(0)
    levels = []
    branches = [{"id": name, "samples": []} for name in ("plus", "minus")]
    for n in range(4):
        levels.append(str(x))
        for branch, c in zip(branches, [(HALF - x, x, HALF), (x, HALF - x, HALF)]):
            if distance(a, b) != HALF or distance(b, c) != HALF:
                raise ValueError(f"Level {n} violates the common measurements. Check the three states.")
            branch["samples"].append({"n": n, "values": {"AC": str(distance(a, c))}})
        x = (1 + x*x) / 4

    def enclose(stop):
        return run("establish-continuum-limits", "limit", {
            "family": "diagonal", "observables": ["AC"], "increments": {"A": {"AC": "1/4"}, "r": flow["q"]},
            "branches": [{"id": b["id"], "samples": b["samples"][:stop]} for b in branches]})

    early, late = enclose(3), enclose(4)
    reports = {}
    for branch in branches:
        value = branch["samples"][-1]["values"]["AC"]
        reports[branch["id"]] = run("test-emergent-geometry", "geometry", {
            "vertices": ["A", "B", "C"], "observed": [["A", "B", "1/2"], ["B", "C", "1/2"]],
            "held_out": [["A", "C", value]]})
    return {"scope": "diagonal_three_state_example", "orbit": levels, "gain": flow["q"],
            "through_level_2": early, "through_level_3": late, "metrics_at_level_3": reports}


if __name__ == "__main__":
    try:
        print(json.dumps(compare(), indent=2))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"Cannot replay three_states.py. {exc}")
