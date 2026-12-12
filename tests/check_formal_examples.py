"""Replay the two bundled formal examples and reject an unrelated failure in either control."""

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "skills"


def run(command, cwd, expected_code):
    """Keep the full checker diagnostic so a failure can be traced to the tested property."""
    result = subprocess.run(command, cwd=cwd, text=True, encoding="utf-8",
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    if result.returncode != expected_code:
        raise RuntimeError(f"Expected exit {expected_code}, got {result.returncode}: {result.stdout}")
    return result.stdout


def check_lean(lean):
    """Check the quantified balance contract, then refute the strict-boundary mutation."""
    source = (SKILLS / "verify-contracts/references/lean/Reserve.lean").read_text(encoding="utf-8")
    original = "if requested ≤ free then"
    if source.count(original) != 1:
        raise RuntimeError("The documented inclusive-boundary mutation no longer has one target")
    for good in (True, False):
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "Reserve.lean"
            path.write_text(source if good else source.replace(original, "if requested < free then"),
                            encoding="utf-8")
            out = run([lean, "-DwarningAsError=true", path.name], scratch, 0 if good else 1)
            if good:
                matches = re.findall(r"^'reserve_exact' depends on axioms: \[([^\]]*)\]$", out, re.M)
                if len(matches) != 1 or set(matches[0].split(", ")) != {
                    "propext", "Classical.choice", "Quot.sound"
                }:
                    raise RuntimeError(f"Missing theorem or unexpected trust assumptions: {out}")
                print(f"Lean accepted reserve_exact with {matches[0]}")
            elif not re.search(r"proved that the proposition\s+reserve 3 3 = some 0\s+is false", out):
                raise RuntimeError(f"Lean failed without refuting the exact-capacity request: {out}")
            else:
                print("Lean rejected the strict implementation on reserve 3 3")


def check_lease_trace(out):
    """Check the ordered lease observations in the guide against the actual TLC trace."""
    states = re.split(r"^State (\d+):[^\n]*\n", out, flags=re.M)
    expected = [("1", "1", "0", "0"), ("2", "2", "0", "0"), ("3", "2", "1", "2")]
    observed = []
    for number, body in zip(states[1::2], states[2::2]):
        current = re.findall(r"\bcurrent = (\d+)", body)
        writes = re.findall(r"write = \[token \|-> (\d+), grantAtCommit \|-> (\d+)\]", body)
        if len(current) != 1 or len(writes) != 1:
            raise RuntimeError(f"Missing or ambiguous lease observation at state {number}: {out}")
        observed.append((number, current[0], *writes[0]))
    if "Error: Invariant FreshAtCommit is violated." not in out or observed != expected:
        raise RuntimeError(f"Expected the unfenced lease witness {expected}, got {observed}. "
                           f"Review Lease.tla and tlc-protocol.md against the TLC output: {out}")
    print("Unfenced states (step, current, token, grantAtCommit):", observed)

def check_tlc(jar):
    """Check the finite fenced model and require its unfenced twin to exhibit a stale write."""
    source = SKILLS / "verify-protocol/references/tlc"
    settings = {}
    for name, expected_code in (("Fenced", 0), ("Unfenced", 12)):
        with tempfile.TemporaryDirectory() as scratch:
            shutil.copy(source / "Lease.tla", scratch)
            config = Path(shutil.copy(source / f"{name}.cfg", scratch))
            # A control with different obligations would not exercise the positive configuration.
            settings[name] = [
                word for line in config.read_text(encoding="utf-8").splitlines()
                for word in line.partition(r"\*")[0].split()
            ]
            out = run(["java", "-Xmx256m", "-XX:+UseParallelGC", "-jar", jar, "-workers", "1",
                       "-config", config.name, "Lease.tla"], scratch, expected_code)
            if name == "Fenced":
                if ("Model checking completed. No error has been found." not in out
                        or not re.search(r"\b5 distinct states found, 0 states left on queue\.", out)):
                    raise RuntimeError(f"TLC did not complete the documented search: {out}")
                print("TLC completed the fenced model with 5 distinct states and an empty queue")
            else:
                check_lease_trace(out)
                print("TLC rejected token 1 committing under grant 2")
    # Only the fence flips. In particular, dropping the invariant from the baseline must fail.
    if settings["Fenced"].count("TRUE") != 1 or [
        "FALSE" if word == "TRUE" else word for word in settings["Fenced"]
    ] != settings["Unfenced"]:
        raise RuntimeError("The two configurations must differ only in their fence setting")


def main():
    """Accept explicit tool artifacts so checking the examples cannot install dependencies."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tla-jar", required=True, type=Path, help="Path to the release tla2tools.jar")
    parser.add_argument("--lean", required=True, type=Path, help="Path to the installed Lean binary")
    args = parser.parse_args()
    check_lean(args.lean.resolve(strict=True))
    check_tlc(args.tla_jar.resolve(strict=True))


if __name__ == "__main__":
    main()
