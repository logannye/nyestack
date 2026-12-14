"""Check preservation of hit counts and compare two-tick ring counts with both CLI models."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
ROUTER = ROOT / "skills/engineering-mode"
THEOREM = ROOT / "skills/verify-coarse-graining/references/Projection.lean"
AXIOMS = "'Projection.preserve' depends on axioms: [propext, Classical.choice, Quot.sound]"
SIGNATURE = """
example {S B : Type} [DecidableEq B] (row : S → List S) (reduced : B → List B)
    (block : S → B) (goal : S → Bool) (event : B → Bool)
    (mass : ∀ x b, ((row x).map block).count b = (reduced (block x)).count b)
    (membership : ∀ x, goal x = event (block x)) (scale horizon : Nat) (x : S) :
    Projection.hits row goal scale horizon x =
      Projection.hits reduced event scale horizon (block x) :=
  Projection.preserve row reduced block goal event mass membership scale horizon x

set_option maxRecDepth 4096
def unanimous (x : Nat) : Bool := x == 0 || x == 15
"""


def choices(x):
    bits = f"{x:04b}"
    return [int(bits[:i] + bits[(i + 1) % 4] + bits[i + 1:], 2) for i in range(4)]


def run(lean):
    rows = [choices(x) for x in range(16)]
    counts = [sum(z in (0, 15) for y in r for z in choices(y)) for r in rows]
    source = THEOREM.read_text() + SIGNATURE + f"def ring (x : Nat) : List Nat := {rows}[x]?.getD []\n"
    for x, count in enumerate(counts):
        source += f"example : Projection.hits ring unanimous 4 2 {x} = {count} := by decide\n"
    with tempfile.TemporaryDirectory() as wd:
        command = [lean, "-DwarningAsError=true", "--stdin"]
        result = subprocess.run(command, cwd=wd, text=True, capture_output=True, input=source, timeout=45)
        if result.returncode or result.stdout.strip() != AXIOMS or result.stderr:
            raise RuntimeError(result.stdout + result.stderr)
        bad = source + "example : Projection.hits ring unanimous 4 2 12 = 4 := by decide\n"
        control = subprocess.run(command, cwd=wd, input=bad, text=True, capture_output=True, timeout=45)
        if control.returncode != 1 or "decide" not in control.stdout or "false" not in control.stdout:
            raise RuntimeError(f"Expected Lean to reject the alternating count for adjacent sites: {control}")
        system = json.loads((ROUTER / "examples/network.json").read_bytes())["system"]
        for start in range(0, 16, 6):
            checks = [dict(id="view", skill="verify-coarse-graining", claim=dict(partition="count-links", exact=True))]
            links = []
            for x in range(start, min(start + 6, 16)):
                claim = dict(initial=x, targets=[0, 15], horizon=2, action=0, event="hit",
                             probability=str(Fraction(counts[x], 16)))
                checks.append(dict(id=f"s{x}", skill="analyze-collective-dynamics", claim=claim))
                links.append(dict(reduction="view", outcome=f"s{x}"))
            plan = dict(version=1, system=system, checks=checks, transfers=links)
            evidence = {c["id"]: {"recompute": True} for c in checks}
            for name, obj in (("plan", plan), ("evidence", evidence)):
                (Path(wd) / name).write_text(json.dumps(obj))
            output = subprocess.check_output([sys.executable, "-IB", ROUTER / "scripts/science.py",
                                              "network", "plan", "evidence"], cwd=wd, timeout=15)
            report = json.loads(output)
            if report["status"] != "verified" or len(report["transfers"]) != len(links):
                raise RuntimeError("Restore the shared ring checks and every requested transfer")
            for check, transfer in zip(checks[1:], report["transfers"]):
                expected = check["claim"]["probability"]
                if (transfer["outcome"] != check["id"] or transfer["status"] != "verified"
                        or transfer["reduced"]["details"]["hit"] != expected
                        or report["checks"][check["id"]]["details"]["hit"] != expected):
                    raise RuntimeError(f"Recheck transition weights and projection for {check['id']}")
    print(AXIOMS)
    print("Lean, enumeration and both CLI models agreed on all 16 starts. False count rejected.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    run(parser.parse_args().lean)
