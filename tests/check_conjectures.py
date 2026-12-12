"""Check the quantified theorem, the counterexample and every published observation with Lean."""

import argparse
import json
from pathlib import Path
import subprocess


SKILL = Path(__file__).resolve().parents[1] / "skills/discover-conjectures"
COMMIT = "f72c35b3f637c8c6571d353742168ab66cc22c00"
STATEMENTS = """
example (n : Nat) : (n * n) % 24 = 1 ↔ n % 2 = 1 ∧ n % 3 ≠ 0 := Square.square_one_iff n
example : 27 % 10 = 7 ∧ (27 * 27) % 24 ≠ 1 := Square.shortcut_fails
"""


def facts():
    for study in ("development", "challenge"):
        path = SKILL / "examples" / (study + ".json")
        for key, row in json.loads(path.read_text())["rows"].items():
            n = int(key)
            props = {"odd": f"{n} % 2 = 1", "avoids3": f"{n} % 3 ≠ 0",
                     "ends7": f"{n} % 10 = 7", "squareOne": f"({n} * {n}) % 24 = 1"}
            for name, prop in props.items():
                negation = "" if row[name] else "¬"
                yield f"example : {negation}({prop}) := by decide\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    lean = parser.parse_args().lean
    if not lean.is_absolute():
        parser.error("Pass the absolute path to Lean 4.29.1")
    version = subprocess.check_output([lean, "--version"], timeout=15, text=True)
    if "version 4.29.1," not in version or f"commit {COMMIT}," not in version:
        raise ValueError(f"Use Lean 4.29.1 at {COMMIT} to replay Square.lean. Got {version}")
    source = (SKILL / "references/Square.lean").read_text(encoding="utf-8")
    observations = list(facts())

    def check(extra, code):
        result = subprocess.run([lean, "-DwarningAsError=true", "--stdin"], encoding="utf-8",
                                input=source + STATEMENTS + "".join(observations) + extra,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
        if result.returncode != code:
            raise ValueError(f"Review Square.lean and example rows. Expected Lean exit {code}. {result.stdout[:2000]}")
        return result.stdout

    output = check("", 0)
    for report in ("'Square.shortcut_fails' does not depend on any axioms",
                   "'Square.square_one_iff' depends on axioms: [propext]"):
        if output.splitlines().count(report) != 1:
            raise ValueError(f"Review proof assumptions in Square.lean and restore {report}")
    false_prediction = "27 * 27 % 24 = 1"
    refusal = check(f"example : {false_prediction} := by decide\n", 1)
    if f"proved that the proposition {false_prediction} is false" not in " ".join(refusal.split()):
        raise ValueError(f"Expected the wrong prediction for 27 to fail specifically. Got {refusal[:1500]}")
    print(f"Lean checked Square.square_one_iff, rejected the shortcut at 27 and verified {len(observations)} facts")


if __name__ == "__main__":
    main()
