"""Check the exported statements and proof terms with an independent Lean installation."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


SKILL = Path(__file__).resolve().parents[1] / "skills/formalize-mathematics"


def replay(lean, directory, problem, evidence, statement):
    (directory / "problem.json").write_text(json.dumps(problem))
    (directory / "evidence.json").write_text(json.dumps(evidence))
    source = subprocess.check_output(
        [sys.executable, "-IB", SKILL / "scripts/export_lean.py", "problem.json", "evidence.json"],
        text=True, cwd=directory, timeout=10)
    if f"theorem frozen_claim {statement} :=" not in source.splitlines():
        raise RuntimeError(f"Changed statement. Compare the exported theorem against {statement}: {source}")
    output = subprocess.check_output(
        [lean, "-DwarningAsError=true", "--stdin"], cwd=directory, input=source,
        stderr=subprocess.STDOUT, text=True, timeout=30)
    if output.strip() != "'frozen_claim' does not depend on any axioms":
        raise RuntimeError(f"Unexpected proof dependencies: {output}")
    return source


def check(lean):
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        source = replay(lean, wd, json.loads((SKILL / "examples/problem.json").read_text()),
                        json.loads((SKILL / "examples/evidence.json").read_text()),
                        "(p0 : Prop) (p1 : Prop) (p2 : Prop) (h0 : (p0 → p1)) (h1 : (p1 → p2)) : (p0 → p2)")
        broken = source.replace(": (p0 → p2) :=", ": (p2 → p0) :=")
        run = subprocess.run([lean, "-DwarningAsError=true", "--stdin"], text=True, input=broken,
                             cwd=wd, capture_output=True, timeout=30)
        if run.returncode != 1 or "type mismatch" not in (run.stdout + run.stderr).lower():
            raise RuntimeError(f"Expected Lean to reject the reversed implication: {run}")
        h = ["hyp", 0]
        replay(lean, wd, {"premises": [["or", "A", "B"]], "goal": ["or", "B", "A"]},
               {"proof": ["cases", h, ["inr", "B", ["hyp", 1]], ["inl", ["hyp", 1], "A"]]},
               "(p0 : Prop) (p1 : Prop) (h0 : (p0 ∨ p1)) : (p1 ∨ p0)")
        replay(lean, wd, {"premises": [["and", "A", "B"]], "goal": ["and", "B", "A"]},
               {"proof": ["pair", ["right", h], ["left", h]]},
               "(p0 : Prop) (p1 : Prop) (h0 : (p0 ∧ p1)) : (p1 ∧ p0)")
        replay(lean, wd, {"premises": [["bottom"]], "goal": "end"},
               {"proof": ["absurd", h, "end"]}, "(p0 : Prop) (h0 : False) : p0")
        for proof in (h, ["left", ["pair", h, ["intro", "Fresh", ["hyp", 1]]]]):
            replay(lean, wd, {"premises": ["P"], "goal": "P"}, {"proof": proof},
                   "(p0 : Prop) (h0 : p0) : p0")
        print("Lean replayed six proofs without axioms and rejected the reversed implication.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    check(parser.parse_args().lean)
