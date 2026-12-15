"""Replay the positive even case of Erdős–Straus and check a false denominator change."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile


SOURCE = Path(__file__).resolve().parents[1] / "skills/prove-arithmetic-reductions/references/Even.lean"
COMMIT = "f72c35b3f637c8c6571d353742168ab66cc22c00"
ROOTS = ("ErdosStraus.evenIdentity", "ErdosStraus.positiveEven")
EXPECTED = [f"'{name}' depends on axioms: [propext, Classical.choice, Quot.sound]" for name in ROOTS]

# Keep the contract separate from the file under review. The k = 1 counterexample
# refutes the changed denominator independently of the type mismatch below.
REFERENCE = """import Even

example (k : Nat) (hk : 0 < k) :
    0 < 2 * k ∧
    (4 : Rat) / ↑(2 * k : Nat) =
      1 / (k : Rat) + 1 / ↑(2 * k : Nat) + 1 / ↑(2 * k : Nat) :=
  ErdosStraus.evenIdentity k hk

example (n : Nat) (hn : 2 ≤ n) (he : 2 ∣ n) :
    ∃ a b c : Nat, a > 0 ∧ b > 0 ∧ c > 0 ∧
      (4 : Rat) / n = 1 / (a : Rat) + 1 / (b : Rat) + 1 / (c : Rat) :=
  ErdosStraus.positiveEven n hn he

example : (4 : Rat) / 2 ≠ 1 + 1/2 + 1/3 := by decide +kernel

#print axioms ErdosStraus.evenIdentity
#print axioms ErdosStraus.positiveEven
"""
CHANGED = """import Even

example (k : Nat) (hk : 0 < k) :
    (4 : Rat) / ↑(2 * k : Nat) =
      1 / (k : Rat) + 1 / ↑(2 * k : Nat) + 1 / ↑(3 * k : Nat) :=
  (ErdosStraus.evenIdentity k hk).2
"""


def check(lean):
    version = subprocess.check_output([lean, "--version"], timeout=15, text=True)
    if "version 4.29.1," not in version or f"commit {COMMIT}," not in version:
        raise ValueError(f"Use Lean 4.29.1 at {COMMIT} to replay Even.lean. Got {version}")
    data = SOURCE.read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        def replay(*args, source=None, code=0):
            result = subprocess.run([lean, "-DwarningAsError=true", *args], cwd=directory,
                                    env={**os.environ, "LEAN_PATH": directory}, input=source,
                                    encoding="utf-8", stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=60)
            if result.returncode != code:
                raise ValueError(f"Check {SOURCE.name} against the positive even target. "
                                 f"Expected Lean exit {code}. Got {result.stdout[:1500]}")
            return result.stdout

        (Path(directory) / SOURCE.name).write_bytes(data)
        replay("-o", "Even.olean", SOURCE.name)
        reports = replay("--stdin", source=REFERENCE).splitlines()
        if reports != EXPECTED:
            raise ValueError(f"Review transitive assumptions for {ROOTS} in Even.lean. "
                             f"Expected {EXPECTED}, got {reports[:5]}")
        refused = replay("--stdin", source=CHANGED, code=1)
        if not all(word in refused for word in ("Type mismatch", "ErdosStraus.evenIdentity", "3 * k")):
            raise ValueError(f"Expected the 3k denominator mismatch. Got {refused[:1500]}")
    print(f"Even.lean SHA-256 {sha256(data).hexdigest()}")
    print(*reports, sep="\n")
    print("Checked positive even denominators, rejected 3k and verified the counterexample at k = 1.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    executable = parser.parse_args().lean
    if not executable.is_absolute():
        parser.error("Pass an absolute path to the pinned Lean 4.29.1 executable")
    check(executable)
