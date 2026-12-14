"""Bind the cut proof to exact stationary pairs emitted by the public runner."""

import argparse
from fractions import Fraction
from itertools import product
import json
from math import lcm
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/analyze-nonequilibrium-systems"
RUNNER = ROOT / "skills/engineering-mode/scripts/science.py"
AXIOMS = """'Currents.cut' depends on axioms: [propext]
'Currents.binaryBalance' depends on axioms: [propext]"""
SIGNATURE = """
open Currents
example (f : Nat → Bool) (es : List Edge) :
    outgoing f es + back f es = incoming f es + across f es := cut f es
example (f : Nat → Bool) (es : List Edge) (h : outgoing f es = incoming f es) :
    across f es = back f es := binaryBalance f es h
"""


def instance(model, data, index):
    labels = model["symbols"]
    if set(labels) != {0, 1} or not data["stationary"]:
        raise ValueError("Use a stationary binary projection")
    pairs = [[Fraction(p) * Fraction(x) for x in row]
             for p, row in zip(model["initial"], model["transition"], strict=True)]
    if data["state"]["pairs"] != [list(map(str, row)) for row in pairs]:
        raise ValueError("Restore source-weighted state pairs")
    obs = data["observed"]
    values = [Fraction(m[i][1-i]) for m in (obs["pairs"], obs["currents"]) for i in (0, 1)]
    scale = lcm(*(x.denominator for row in pairs for x in row), *(x.denominator for x in values))
    edges = ", ".join(f"⟨{i}, {j}, {int(x * scale)}⟩" for i, row in enumerate(pairs)
                      for j, x in enumerate(row) if x)
    enter, leave, net01, net10 = (int(x * scale) for x in values)
    if min(enter, leave) < 0:
        raise ValueError("Pair mass cannot be negative")
    return f"""
namespace Probe{index}
def edges : List Edge := [{edges}]
def sensor (i : Nat) : Bool := (({labels} : List Nat)[i]?.getD 0) == 1
example : outgoing sensor edges = incoming sensor edges := by decide
example : across sensor edges = {leave} := by decide
example : back sensor edges = {enter} := by decide
example : ({net01} : Int) = (back sensor edges : Int) - across sensor edges := by decide
example : ({net10} : Int) = (across sensor edges : Int) - back sensor edges := by decide
end Probe{index}
"""


def run(lean):
    source = (SKILL / "references/Currents.lean").read_text() + SIGNATURE
    problem = json.loads((SKILL / "examples/problem.json").read_bytes())
    examples = RUNNER.parents[1] / "examples"
    statements = []
    with tempfile.TemporaryDirectory() as wd:
        def cli(mode, plan, evidence):
            args = [sys.executable, "-IB", RUNNER, mode, plan, evidence]
            return json.loads(subprocess.check_output(args, cwd=wd, timeout=15))

        def check(content):
            return subprocess.run([lean, "-DwarningAsError=true", "--stdin"], cwd=wd, input=source + content,
                                  text=True, capture_output=True, timeout=45)

        model = problem["system"]
        for weight in (0, 2, 3, 4):
            p = Fraction(weight, 4)
            model["transition"] = [[str((0, p, 1-p)[(j-i) % 3]) for j in range(3)] for i in range(3)]
            problem["claim"]["balanced"] = weight == 2
            for labels in product((0, 1), repeat=3):
                if len(set(labels)) == 1:
                    continue
                model["symbols"] = list(labels)
                plan = Path(wd) / "problem.json"
                plan.write_text(json.dumps(problem))
                data = cli(SKILL.name, plan, SKILL / "examples/evidence.json")["details"]
                statements.append(instance(model, data, len(statements)))
        report = cli("organization", examples / "organization.json", examples / "sweeps.json")
        ring = report["ring"]
        data = report["checks"]["currents"]["details"]
        if data["state"]["currents"][0][1] != "1/6" or data["visible"]:
            raise ValueError("Inspect the calibrated ring and its observation map")
        statements.append(instance(ring, data, len(statements)))
        result = check("".join(statements))
        if result.returncode or result.stdout.strip() != AXIOMS or result.stderr:
            raise RuntimeError(result.stdout + result.stderr)
        data["observed"]["currents"][0][1] = "1/6"
        control = check(instance(ring, data, 0))
        if control.returncode != 1 or "decide" not in control.stdout or "false" not in control.stdout:
            raise RuntimeError("Expected Lean to reject a state current copied into a binary observation")
    print(AXIOMS)
    print(f"Lean checked {len(statements)} CLI projections and rejected a hidden current reported as visible.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    run(parser.parse_args().lean)
