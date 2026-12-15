"""Replay the exact Ramsey threshold against independent definitions and reject a weakened triangle."""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "skills/lift-computational-certificates/references/Ramsey33.lean"
REFERENCE = """
def reference (size : Nat) : Prop :=
  ∀ color : Fin size → Fin size → Bool,
    ∃ a b c : Fin size, a < b ∧ b < c ∧
      color a b = color a c ∧ color a c = color b c

example : reference 6 ∧ ∀ n : Nat, n < 6 → ¬ reference n := target
example : ¬ reference 5 := separates.2
"""
COMMIT = "f72c35b3f637c8c6571d353742168ab66cc22c00"


def check_search(lean):
    """Follow the generated proof through the existing exporter into a fresh Lean process."""
    search = ROOT / "skills/search-formal-proofs/scripts/search.py"
    formal = ROOT / "skills/formalize-mathematics"
    goal = formal / "examples/problem.json"
    signature = "theorem frozen_claim (p0 : Prop) (p1 : Prop) (p2 : Prop) (h0 : (p0 → p1)) (h1 : (p1 → p2)) : (p0 → p2) :="
    with tempfile.TemporaryDirectory() as tmp:
        proof = Path(tmp) / "proof.json"
        proof.write_bytes(subprocess.check_output([sys.executable, "-IB", search, goal, "--depth", "2"],
                                                  cwd=tmp, timeout=10))
        source = subprocess.check_output([sys.executable, "-IB", formal / "scripts/export_lean.py", goal, proof],
                                         cwd=tmp, text=True, timeout=10)
        if signature not in source.splitlines():
            raise ValueError(f"{search}: exported implication changed. Compare with {signature}")
        report = subprocess.check_output([lean, "-DwarningAsError=true", "--stdin"], cwd=tmp,
                                         input=source, text=True, timeout=30)
        if report.strip() != "'frozen_claim' does not depend on any axioms":
            raise ValueError(f"{search}: check the assumptions of the generated proof. Got {report}")
    print("Replayed the generated implication chain in Lean without axioms.")


def check(lean):
    version = subprocess.check_output([lean, "--version"], text=True, timeout=15)
    if "version 4.29.1," not in version or f"commit {COMMIT}," not in version:
        raise ValueError(f"Use Lean 4.29.1 at {COMMIT}, got {version!r}")
    check_search(lean)
    source = FILE.read_text(encoding="utf-8")

    def run(extra):
        with tempfile.TemporaryDirectory() as directory:
            return subprocess.run([lean, "-DwarningAsError=true", "--stdin"], cwd=directory,
                                  input=source + REFERENCE + extra, text=True, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, timeout=45)

    result = run("")
    expected = ["'lower' does not depend on any axioms"]
    expected.extend(f"'{name}' depends on axioms: [propext]" for name in ("upper", "target", "separates"))
    if result.returncode or any(result.stdout.splitlines().count(line) != 1 for line in expected):
        raise ValueError(f"{FILE}: check declaration types and axiom reports, then rerun. {result.stdout[:1500]}")
    for term in ("upper", "separates.1"):
        wrong = run(f"example : reference 5 := {term}\n")
        if wrong.returncode != 1 or "type mismatch" not in wrong.stdout.lower() or "reference 5" not in wrong.stdout:
            raise ValueError(f"Expected a five-vertex type mismatch for {term}. {wrong.stdout[:1500]}")
    print("Checked the Ramsey threshold, assumptions and both rejected five-vertex substitutions.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    args = parser.parse_args()
    if not args.lean.is_absolute():
        parser.error("Pass the absolute path to Lean 4.29.1")
    check(args.lean)
