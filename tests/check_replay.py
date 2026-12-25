"""Check the per-key latest revision model against the Python observer at each cut."""

import argparse
from itertools import product
from pathlib import Path
from runpy import run_path
import subprocess


SKILL = Path(__file__).resolve().parents[1] / "skills/verify-incremental-computation"
COMMIT = "6be762c4573d467cf3159beda61a8e74cc269a36"
CLAIM = "advance 0 [2, 1] = 2"
STATEMENTS = """
open Replay
example (xs ys : List Nat) : advance (advance 0 xs) ys = advance 0 (xs ++ ys) := resume xs ys
example (s n : Nat) (xs : List Nat) :
    advance s xs ≤ n ↔ s ≤ n ∧ ∀ r ∈ xs, r ≤ n := bound s n xs
example (α : Type) (p : Nat → Option α) (xs ys : List Nat) :
    (∀ r, r ∈ ys ↔ r ∈ xs) → advance 0 ys = advance 0 xs ∧
    visible p (advance 0 ys) = visible p (advance 0 xs) := reconciled p xs ys
example : visible exampleValue (advance 0 [2]) = none ∧
    visible exampleValue (advance (advance 0 [2]) [1]) = none ∧
    visible exampleValue (advance 0 [1]) = some (1, 7) := resurrection
""" + f"example : {CLAIM} := by decide\n"

# Each base-four digit selects a key and a version. Encode an absent row as (0, 0).
TABLE = """
#eval show IO Unit from do
  for n in [:1024] do
    let digits := (List.range 5).map fun i => n / 4^(4-i) % 4
    for cut in [1:6] do
      let history := fun k => ((digits.take cut).filter fun d => d / 2 == k).map fun d => d % 2 + 1
      let a := visible (fun r => some (if r = 1 then 5 else 4)) (advance 0 (history 0))
      let b := visible exampleValue (advance 0 (history 1))
      IO.println s!"R {n} {cut} {a.getD (0, 0)} {b.getD (0, 0)}"
"""


def run(lean, source, expected=0, table=""):
    proc = subprocess.run([lean, "-DwarningAsError=true", "--stdin"], input=source + STATEMENTS + table,
                          encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    if proc.returncode != expected:
        raise ValueError(f"Replay.lean expected Lean exit {expected}: {proc.stdout[:1800]}")
    return proc.stdout


def compare(output):
    check = run_path(str(SKILL / "scripts/check.py"))["check"]
    events = [["a", 1, 5], ["a", 2, 4], ["b", 1, 7], ["b", 2, None]]
    policy = {"snapshot": "trial", "cuts": [1, 2, 3, 4, 5]}
    results = iter(line for line in output.splitlines() if line.startswith("R "))
    for n, order in enumerate(product(events, repeat=5)):
        views = []
        for cut in policy["cuts"]:
            rows, pairs = [], []
            for key in ("a", "b"):
                candidates = [row for row in order[:cut] if row[0] == key]
                winner = max(candidates, key=lambda row: row[1], default=None)
                if winner and winner[2] is not None:
                    rows.append(winner)
                    pairs.append(tuple(winner[1:]))
                else:
                    pairs.append((0, 0))
            expected = f"R {n} {cut} {pairs[0]} {pairs[1]}"
            if next(results, None) != expected:
                raise ValueError(f"Review version and deletion semantics. Expected {expected}")
            views.append({"after": cut, "rows": rows})
        facts = {"snapshot": "trial", "events": list(order), "views": views}
        check(policy, facts)
        for i, view in enumerate(views):
            # Toggle the live row for b at just this cut, leaving later views intact.
            rows = [row for row in view["rows"] if row[0] != "b"]
            if len(rows) == len(view["rows"]):
                rows.append(events[2])
            wrong = [*views]
            wrong[i] = {**view, "rows": rows}
            try:
                check(policy, {**facts, "views": wrong})
            except ValueError as exc:
                if f"facts.views[{i}].rows" not in str(exc):
                    raise
            else:
                raise ValueError(f"Incorrect view accepted at history {n}, cut {i + 1}. Check key b.")
    if next(results, None) is not None:
        raise ValueError("Unexpected extra Lean replay results")
    print("1,024 histories agreed across Lean, reference and Python at 5,120 cuts. Rejected 5,120 wrong views.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    args = parser.parse_args()
    if not args.lean.is_absolute():
        parser.error("Pass the absolute path to the pinned Lean binary")
    lean = args.lean.resolve(strict=True)
    version = subprocess.check_output([lean, "--version"], timeout=15, text=True)
    if "version 4.37.1," not in version or f"commit {COMMIT}," not in version:
        raise ValueError(f"Expected Lean 4.37.1 at {COMMIT}, got {version}")
    source = (SKILL / "references/Replay.lean").read_text(encoding="utf-8")
    step = "max current incoming"
    if source.count(step) != 1:
        raise ValueError("Replay.lean must have one update step for the replay control")
    # Commute the corresponding conjunct in the induction step of the alternative proof.
    alternate = source.replace(step, "max incoming current").replace(
        "    exact and_assoc", "    exact (and_congr and_comm Iff.rfl).trans and_assoc")
    run(lean, alternate)
    rejection = run(lean, source.replace(step, "if incoming = 0 then current else incoming"), 1)
    if f"proved that the proposition {CLAIM} is false" not in " ".join(rejection.split()):
        raise ValueError(f"The last-arrival rule did not refute {CLAIM}. Review the control.")
    output = run(lean, source, table=TABLE)
    for name in ("resume", "bound", "reconciled", "resurrection"):
        report = "does not depend on any axioms" if name == "resurrection" else "depends on axioms: [propext, Quot.sound]"
        if output.splitlines().count(f"'Replay.{name}' {report}") != 1:
            raise ValueError(f"Review Replay.{name} and restore its expected axiom report")
    print("Lean checked 4 replay theorems, accepted commuted max and rejected last arrival wins")
    compare(output)


if __name__ == "__main__":
    main()
