"""Check a Lean 4.29.1 statement, its axiom report and rejected substitutions."""

import argparse
from pathlib import Path
import subprocess
import tempfile


COMMIT = "f72c35b3f637c8c6571d353742168ab66cc22c00"


def check(lean, path, contract, reports, controls):
    source = path.read_text(encoding="utf-8")
    command = [lean, "-DwarningAsError=true", "--stdin"]

    def run(text):
        with tempfile.TemporaryDirectory() as tmp:
            return subprocess.run(command, cwd=tmp, input=text, text=True, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, timeout=45)

    result = run(source + contract)
    actual = [line for line in result.stdout.splitlines() if "depend" in line and "axioms" in line]
    if result.returncode or actual != reports:
        raise ValueError(f"{path}: check contract and axiom reports, then rerun {command[0]}. {result.stdout[-1600:]}")
    for statement, target in controls:
        bad = run(source + contract + statement + "\n")
        diagnostic = bad.stdout[len(result.stdout):] if bad.stdout.startswith(result.stdout) else ""
        if bad.returncode != 1 or "type mismatch" not in diagnostic.lower() or target not in diagnostic:
            raise ValueError(f"{path}: expected the rejected type {target}. Inspect control {statement}."
                             f" {bad.stdout[-800:]}")
    print(f"{path.name}: replayed statements and axiom reports, rejected {len(controls)} invalid substitutions.")


def pinned_lean():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    lean = parser.parse_args().lean
    if not lean.is_absolute():
        parser.error("Pass the absolute path to Lean 4.29.1")
    version = subprocess.check_output([lean, "--version"], text=True, timeout=15)
    if "version 4.29.1," not in version or f"commit {COMMIT}," not in version:
        parser.error(f"Use Lean 4.29.1 at {COMMIT}, got {version!r}")
    return lean
