"""Replay the one-step theorem and compare the real CLI with a separate allocation oracle."""

import argparse
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "skills/engineering-mode/scripts/science.py"
THEOREM = ROOT / "skills/verify-regulation/references/Regulation.lean"
AXIOMS = """'Regulation.commonAction' depends on axioms: [propext, Quot.sound]
'Regulation.policy' depends on axioms: [propext, Classical.choice, Quot.sound]
'Regulation.obstruction' does not depend on any axioms"""

SIGNATURE = """
example {X Y U : Type} [DecidableEq Y] (xs : List X) (ys : List Y) (us : List U)
    (see : X → Y) (ok : X → U → Bool) :
    Regulation.check xs ys us see ok = true ↔
      ∃ rule : {y // y ∈ ys} → U, ∀ y, rule y ∈ us ∧
        ∀ x ∈ xs, see x = y.val → ok x (rule y) = true :=
  Regulation.policy xs ys us see ok
"""


def run(lean):
    source = THEOREM.read_text() + SIGNATURE
    states = [(2, 0), (0, 2), (2, 1), (1, 2)]
    cases = []
    for labels in product((0, 1), repeat=4):
        possible = any(all(c <= 2 - rule[y] and r <= 1 + rule[y]
                           for (c, r), y in zip(states, labels))
                       for rule in product((0, 1), repeat=2))
        cases.append((labels, possible))
        source += (f"example : Regulation.check [0,1,2,3] [0,1] [0,1] "
                   f"(fun i : Nat => {list(labels)}[i]?.getD 0) "
                   f"(fun x u : Nat => decide (x % 2 = u)) = {str(possible).lower()} := by decide\n")
    with tempfile.TemporaryDirectory() as wd:
        command = [lean, "-DwarningAsError=true", "--stdin"]
        result = subprocess.run(command, cwd=wd, text=True, capture_output=True, input=source, timeout=45)
        if result.returncode or result.stdout.strip() != AXIOMS or result.stderr:
            raise RuntimeError(result.stdout + result.stderr)
        bad = source.replace("x % 2 = u", "x % 2 = x % 2", 1)
        control = subprocess.run(command, cwd=wd, input=bad, text=True, capture_output=True, timeout=45)
        if control.returncode != 1 or "decide" not in control.stdout or "false" not in control.stdout:
            raise RuntimeError(f"Expected a false queue claim in Lean: {control}")
        plan = {"version": 1, "checks": []}
        evidence = {}
        for i, (labels, possible) in enumerate(cases):
            key = f"sensor-{i}"
            system = dict(version=1, kind="finite", initial=[0, 1, 2, 3], safe=[0, 1, 2, 3, 4],
                          observe=[*labels, 2, 3],
                          next=[[[4], [5]], [[5], [4]]] * 2 + [[[4], [4]], [[5], [5]]])
            problem = dict(system=system, claim=dict(horizon=1, possible=possible))
            plan["checks"].append(dict(id=key, skill="verify-regulation", problem=problem))
            evidence[key] = {"search": True}
        for filename, obj in (("questions", plan), ("proofs", evidence)):
            (Path(wd) / filename).write_text(json.dumps(obj))
        out = subprocess.check_output([sys.executable, "-IB", RUNNER, "bundle", "questions", "proofs"],
                                      cwd=wd, timeout=15)
        report = json.loads(out)
        if report["status"] != "verified" or set(report["checks"]) != set(evidence) or any(
                report["checks"][f"sensor-{i}"]["details"]["possible"] is not possible
                for i, (_, possible) in enumerate(cases)):
            raise RuntimeError("Compare every one-step decision with the allocation rule")
    print(AXIOMS)
    print("Lean and the installed-format CLI agreed with direct allocation on all 16 sensors. False claim rejected.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    run(parser.parse_args().lean)
