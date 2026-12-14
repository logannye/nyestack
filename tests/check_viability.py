"""Check the safety-game theorems, then validate actual CLI certificates in Lean."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/verify-system-viability"
RUNNER = ROOT / "skills/engineering-mode/scripts/science.py"
AXIOMS = """'Viability.exclusion' does not depend on any axioms
'Viability.exactKernel' does not depend on any axioms"""
SIGNATURE = """
open Viability
example {S A : Type} (safe : S → Prop) (step : S → A → S → Prop)
    (inside : S → Bool) (pick : S → A) (rank : S → Nat)
    (good : closed safe step inside pick) (bad : descends safe step inside rank)
    (moves : ∀ x, ∃ a y, step x a y) (x : S) :
    inside x ↔ ∀ h, survive safe step h x :=
  exactKernel safe step inside pick rank good bad moves x
example {S A : Type} (safe : S → Prop) (step : S → A → S → Prop)
    (inside : S → Bool) (rank : S → Nat)
    (bad : descends safe step inside rank)
    (moves : ∀ x, ∃ a y, step x a y)
    (x : S) (outside : ¬ inside x) : ¬ survive safe step (rank x) x :=
  exclusion safe step inside rank bad moves _ x outside (Nat.le_refl _)
"""


def instance(problem, result):
    rows = problem["system"]["rows"]
    width = 1 + max(a["action"] for row in rows for a in row)
    targets = [[[] for _ in range(width)] for _ in rows]
    for x, row in enumerate(rows):
        for option in row:
            targets[x][option["action"]] = option["successors"]
    picks = [a if a is not None else 0 for a in result["policy"]]
    ranks = [r if r is not None else 0 for r in result["ranks"]]
    if any(not 0 <= a < width for a in picks):
        raise ValueError("The policy contains an out-of-range action")
    return f"""
abbrev State := Fin {len(rows)}
abbrev Action := Fin {width}
def edges : List (List (List Nat)) := {targets}
def step (x : State) (a : Action) (y : State) : Prop :=
  ((edges[x.val]?.getD [])[a.val]?.getD []).contains y.val = true
def safe (x : State) : Prop := {problem['claim']['safe']}.contains x.val = true
def inside (x : State) : Bool := {result['kernel']}.contains x.val
def pick (x : State) : Action := ⟨{picks}[x.val]?.getD 0, by revert x; decide⟩
def rank (x : State) : Nat := {ranks}[x.val]?.getD 0
example : ∀ x, ∃ a y, step x a y := by unfold step; decide
example : closed safe step inside pick := by unfold closed safe step; decide
example : descends safe step inside rank := by unfold descends safe step; decide
"""


def run(lean):
    source = (SKILL / "references/Viability.lean").read_text() + SIGNATURE
    problem = json.loads((SKILL / "examples/problem.json").read_bytes())
    with tempfile.TemporaryDirectory() as wd:
        command = [lean, "-DwarningAsError=true", "--stdin"]
        for label in ("baseline", "lost"):
            if label == "lost":
                problem["system"]["rows"][0][1]["successors"].append(2)
                problem["claim"]["possible"] = False
            (Path(wd) / "game.json").write_text(json.dumps(problem))
            args = [sys.executable, "-IB", RUNNER, SKILL.name, "game.json", SKILL / "examples/evidence.json"]
            report = json.loads(subprocess.check_output(args, cwd=wd, timeout=15))
            result = report["details"]
            if report["status"] != "verified" or result["kernel"] != ([0] if label == "baseline" else []):
                raise RuntimeError(f"Inspect the CLI kernel for {label}")
            statement = source + instance(problem, result)
            checked = subprocess.run(command, cwd=wd, input=statement, text=True, capture_output=True, timeout=45)
            if checked.returncode or checked.stdout.strip() != AXIOMS or checked.stderr:
                raise RuntimeError(checked.stdout + checked.stderr)
            if label == "baseline":
                result["policy"][0] = 0
            else:
                result["ranks"][0] = 0
            control = subprocess.run(command, cwd=wd, input=source + instance(problem, result),
                                     text=True, capture_output=True, timeout=45)
            if control.returncode != 1 or "decide" not in control.stdout or "false" not in control.stdout:
                raise RuntimeError(f"Expected Lean to disprove the altered {label} certificate: {control.stdout}")
        examples = RUNNER.parents[1] / "examples"
        args = [sys.executable, "-IB", RUNNER, "resilience", examples / "resilience.json", examples / "recompute.json"]
        report = json.loads(subprocess.check_output(args, cwd=wd, timeout=15))
        for name, fixed in (("fixed", True), ("adaptive", False)):
            rows = []
            for menu in report["chain"]["rows"]:
                rows.append([dict(action=c["action"], successors=[i for i, w in enumerate(c["weights"]) if w])
                             for c in menu if not fixed or c["action"] == 1])
            problem = dict(system=dict(rows=rows), claim=dict(safe=list(range(9))))
            result = report["checks"][name]["details"]
            if result["kernel"] != ([] if fixed else list(range(8))):
                raise RuntimeError(f"Inspect the {name} review queue and selected action")
            checked = subprocess.run(command, cwd=wd, input=source + instance(problem, result),
                                     text=True, capture_output=True, timeout=45)
            if checked.returncode or checked.stdout.strip() != AXIOMS or checked.stderr:
                raise RuntimeError(checked.stdout + checked.stderr)
    print(AXIOMS)
    print("Lean checked four CLI certificates including both queue games and rejected both a losing action and a false rank.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    run(parser.parse_args().lean)
