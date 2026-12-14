"""Check the Price identity and the terms produced by the installed-style CLI."""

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
SKILL = ROOT / "skills/study-evolutionary-dynamics"
RUNNER = ROOT / "skills/engineering-mode/scripts/science.py"
AXIOMS = """'Attribution.transmission' depends on axioms: [propext]
'Attribution.price' depends on axioms: [propext]"""
SIGNATURE = """
open Attribution
example (xs : List (Int × Int)) :
    differences xs = descendants xs - represented xs := transmission xs
example (source : List Int) (xs : List (Int × Int)) :
    (source.length : Int) * descendants xs - (xs.length : Int) * source.sum =
    between source xs + within source xs := price source xs
"""


def instance(system, result):
    old, new = ([Fraction(x) for x in system[key]] for key in ("before", "after"))
    unit = lcm(*(x.denominator for x in old + new))
    source = [int(x * unit) for x in old]
    pairs = [(source[i], int(x * unit)) for i, x in zip(system["parents"], new, strict=True)]
    terms = []
    for expr, key in [(f"between {source} {pairs}", "between"), (f"within {source} {pairs}", "within"),
                      (f"({len(old)} * descendants {pairs} - {len(new)} * ({source} : List Int).sum)", "change")]:
        value = Fraction(result[key]) * unit * len(old) * len(new)
        if value.denominator != 1:
            raise ValueError(f"{key}: CLI disagrees with the common unit and population sizes")
        terms.append(f"example : {expr} = ({value}) := by decide\n")
    return "".join(terms)


def run(lean):
    source = (SKILL / "references/Attribution.lean").read_text() + SIGNATURE
    statements = []
    problem = json.loads((SKILL / "examples/problem.json").read_bytes())
    examples = RUNNER.parents[1] / "examples"
    with tempfile.TemporaryDirectory() as wd:
        def cli(mode, plan, evidence):
            args = [sys.executable, "-IB", RUNNER, mode, plan, evidence]
            return json.loads(subprocess.check_output(args, cwd=wd, timeout=15))

        def check(content):
            return subprocess.run([lean, "-DwarningAsError=true", "--stdin"], cwd=wd, input=source + content,
                                  text=True, capture_output=True, timeout=45)

        for old, new in [([6, 4], [2, 0]), ([-1, "3/5"], ["-2/3", 0, 1]), ([0, 1, 7], [2]), ([1], [1])]:
            for parents in product(range(len(old)), repeat=len(new)):
                represented = sum(Fraction(old[i]) for i in parents) / len(new)
                system = dict(problem["system"], before=old, after=new, parents=parents)
                claim = dict(between=str(represented - sum(map(Fraction, old)) / len(old)),
                             within=str(sum(map(Fraction, new)) / len(new) - represented))
                path = Path(wd) / "problem.json"
                path.write_text(json.dumps(dict(system=system, claim=claim)))
                report = cli(SKILL.name, path, SKILL / "examples/evidence.json")
                statements.append(instance(system, report["details"]))
        report = cli("adaptation", examples / "adaptation.json", examples / "outcomes.json")
        result = report["checks"]["ancestry"]["details"]
        if report["first_transition"] != [0, 3] or result["between"] != "-1" or result["within"] != "-3":
            raise RuntimeError("Inspect the disclosed transition and its audit table")
        statements.append(instance(problem["system"], result))
        checked = check("".join(statements))
        if checked.returncode or checked.stdout.strip() != AXIOMS or checked.stderr:
            raise RuntimeError(checked.stdout + checked.stderr)
        altered = dict(result, between="0", within="-4")
        control = check(instance(problem["system"], altered))
        if control.returncode != 1 or "decide" not in control.stdout or "false" not in control.stdout:
            raise RuntimeError("Expected Lean to disprove a redistribution preserving the total change")
    print(AXIOMS)
    print(f"Lean checked {len(statements)} CLI decompositions and rejected a false split with the correct total.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    run(parser.parse_args().lean)
