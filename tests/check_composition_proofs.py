"""Check the composition theorems, then compare Lean, finite oracles and the shipped evaluators."""

import argparse
from itertools import product
from pathlib import Path
import re
from runpy import run_path
import subprocess


SKILL = Path(__file__).resolve().parents[1] / "skills/compose-guarantees"
LEAN_COMMIT = "6be762c4573d467cf3159beda61a8e74cc269a36"
AXIOMS = {name: {"propext", "Quot.sound"} for name in (
    "rankCertificate_iff", "synchronize", "joint_progress", "circular_witness",
    "boot_order",)}
AXIOMS.update({name: {"propext"} for name in (
    "fitsBudget_iff", "memory_within_budget", "no_rank", "reachable_boot")})

CONTROLS = (
    ("decide (rank d < rank s)", "decide (rank d ≤ rank s)", "rankCertificate waits flat = false"),
    ("decide (bounds.sum ≤ capacity)", "decide (bounds.sum < capacity)", "fitsBudget [2, 3] 5 = true"),
)
EXAMPLES = """
open Startup
def flat (_ : Service) : Nat := 0
example : rankCertificate boot level = true := by decide
example : fitsBudget [2, 3] 4 = false := by decide
""" + "".join(f"example : {claim} := by decide\n" for _, _, claim in CONTROLS)

# Bit 3*s+d means s needs d. Ternary digits in service order index the 27 possible rank tuples.
TABLE = """
#eval show IO Unit from do
  for g in [:512] do
    let needs := fun (s : Fin 3) => (List.finRange 3).filter fun d => g.testBit (3 * s.val + d.val)
    let bits := (List.range 27).map fun r =>
      let rank := fun (s : Fin 3) => r / 3^(2 - s.val) % 3
      if rankCertificate needs rank then '1' else '0'
    IO.println s!"NYE_GRAPH {g} {String.ofList bits}"
  for x in [:3] do
    for y in [:3] do
      let bits := (List.range 5).map fun cap => if fitsBudget [x, y] cap then '1' else '0'
      IO.println s!"NYE_BUDGET {3*x+y} {String.ofList bits}"
"""


def check_axioms(output):
    """Require one explicit trust report for each reviewed theorem."""
    reports = re.findall(r"^'Startup\.(\w+)' depends on axioms: \[([^\]]*)\]$", output, re.M)
    for name, expected in AXIOMS.items():
        actual = [set(values.split(", ")) for theorem, values in reports if theorem == name]
        if actual != [expected]:
            raise ValueError(f"Startup.{name}: expected one axiom report with {sorted(expected)}, got {actual}. "
                             "Review the statement and dependencies and restore the named #print axioms.")


def run(lean, source, code=0):
    result = subprocess.run([lean, "-DwarningAsError=true", "--stdin"], input=source, encoding="utf-8",
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    if result.returncode != code:
        raise ValueError(f"Startup.lean: expected Lean exit {code}, got {result.returncode}:\n{result.stdout}")
    return result.stdout


def check_proofs(lean):
    version = subprocess.check_output([lean, "--version"], text=True, timeout=15).strip()
    if "version 4.37.1," not in version or f"commit {LEAN_COMMIT}," not in version:
        raise ValueError(f"Expected Lean 4.37.1 at {LEAN_COMMIT}, got {version}")
    source = (SKILL / "references/Startup.lean").read_text(encoding="utf-8")
    check_axioms(run(lean, source + EXAMPLES))
    for original, mutation, claim in CONTROLS:
        if source.count(original) != 1:
            raise ValueError(f"Startup.lean: update the control to target exactly one {original!r}")
        out = run(lean, source.replace(original, mutation) + EXAMPLES, 1)
        if f"proved that the proposition {claim} is false" not in " ".join(out.split()):
            raise ValueError(f"Lean failed without refuting {claim}:\n{out}")
        print(f"Lean rejected {mutation} on {claim}")
    output = run(lean, source + EXAMPLES + TABLE)
    check_axioms(output)
    print(f"{version} checked {len(AXIOMS)} named theorems and their axiom sets")
    return output


def rows(output, label, count, width):
    found = {}
    for line in output.splitlines():
        if line.startswith(label + " "):
            _, key, bits = line.split()
            index = int(key)
            if index in found or len(bits) != width or set(bits) - {"0", "1"}:
                raise ValueError(f"Duplicate or invalid Lean result: {line}")
            found[index] = bits
    if set(found) != set(range(count)):
        raise ValueError(f"Missing or unexpected {label} results, expected indices 0 through {count - 1}")
    return found


def check_startup(output, evaluate):
    graphs = rows(output, "NYE_GRAPH", 512, 27)
    names = ["a", "b", "c"]
    ranks = list(product(range(3), repeat=3))
    accepted = certificates = 0
    for mask, bits in graphs.items():
        edges = [(s, d) for i, (s, d) in enumerate(product(range(3), repeat=2)) if mask & (1 << i)]
        valid = {r for r in ranks if all(r[d] < r[s] for s, d in edges)}
        if valid != {r for r, bit in zip(ranks, bits) if bit == "1"}:
            raise ValueError(f"Graph {mask}: Lean certificate set differs from strict ordering on {edges}")
        certificates += len(valid)
        needs = {name: [names[d] for s, d in edges if s == i] for i, name in enumerate(names)}
        try:
            result = evaluate({"kind": "startup", "services": names}, {"needs": needs})
        except ValueError:
            if valid:
                raise ValueError(f"Graph {mask}: Python rejected a graph with valid ranks {valid}")
        else:
            rank = result["rank"]
            if (set(rank) != set(names) or any(type(v) is not int for v in rank.values())
                    or tuple(rank[name] for name in names) not in valid):
                raise ValueError(f"Graph {mask}: Python returned an invalid certificate {rank} for {needs}")
            accepted += 1
    if (accepted, certificates) != (25, 123):
        raise ValueError(f"Expected 25 acyclic graphs and 123 valid certificates, got {accepted} and {certificates}")
    print("512 graphs, 13,824 rank comparisons, 123 valid certificates, 25 Python accepts and 487 holds")


def check_budgets(output, evaluate):
    budgets = rows(output, "NYE_BUDGET", 9, 5)
    for index, (x, y) in enumerate(product(range(3), repeat=2)):
        for cap, bit in enumerate(budgets[index]):
            rule = {"kind": "budget", "limit": cap, "unit": "MiB", "phases": {"p": ["x", "y"]}}
            facts = {"unit": "MiB", "phases": {"p": {"x": x, "y": y}}}
            fits = x + y <= cap
            if (bit == "1") != fits:
                raise ValueError(f"Budget {x}+{y} ≤ {cap}: Lean returned {bit}, expected {fits}")
            try:
                observed = evaluate(rule, facts)
            except ValueError:
                if fits:
                    raise ValueError(f"Python rejected a valid budget {x}+{y} ≤ {cap}")
            else:
                if not fits or observed != {"totals": {"p": x + y}, "limit": cap, "unit": "MiB"}:
                    raise ValueError(f"Budget {x}+{y} ≤ {cap}: Python returned an invalid witness {observed}")
    print("45 budget comparisons including exact capacity, over-budget totals and zero")



def check_handoffs(lean):
    source = (SKILL / "references/Handoff.lean").read_text(encoding="utf-8")
    code = """
open Handoff
#eval show IO Unit from do
  for scale in [1,1000] do
    for key in [:2] do
      for a in [:4] do
        for b in [:4] do
          let bits := (List.range 16).map fun i =>
            if accepts ⟨key,a,b⟩ ⟨0,i / 4 * scale,i % 4 * scale⟩ scale then '1' else '0'
          let n := (if scale == 1 then 0 else 32) + key * 16 + a * 4 + b
          IO.println s!"NYE_BIND {n} {String.ofList bits}"
"""
    observed = rows(run(lean, source + code), "NYE_BIND", 64, 16)
    bind = run_path(str(SKILL / "scripts/predicates.py"))["bind"]
    key = {"window": {"start": 4, "end": 8}, "metric": "lag", "unit": "ms",
           "inputs_sha256": "a" * 64, "subject_sha256": "b" * 64}
    for i, (scale, drift, a, b) in enumerate(product((1, 1000), range(2), range(4), range(4))):
        provider = dict(key, metric="delay") if drift else key
        for j, (lo, hi) in enumerate(product(range(4), repeat=2)):
            want = not drift and lo <= a <= b <= hi
            rule = dict(kind="interval", unit="ms" if scale == 1 else "us", min=lo * scale, max=hi * scale)
            try:
                report = bind(rule, key, provider, [a, b], "equal" if scale == 1 else "ms-to-us")
                if report["producer"] != [a * scale, b * scale]:
                    raise AssertionError(f"Wrong lifted range in {report}")
            except ValueError:
                passed = False
            else:
                passed = True
            if passed != want or (observed[i][j] == "1") != want:
                raise ValueError(f"Handoff.lean and predicates.py disagree with interval inclusion at {i}/{j}")
    print("1,024 bounded handoffs compared to Lean and integer inclusion, including off-key and invalid intervals")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True, help="Absolute path to the pinned Lean binary")
    args = parser.parse_args()
    if not args.lean.is_absolute():
        parser.error("--lean requires an absolute path to the installed Lean binary")
    output = check_proofs(args.lean.resolve(strict=True))
    evaluate = run_path(str(SKILL / "scripts/predicates.py"))["evaluate"]
    check_startup(output, evaluate)
    check_budgets(output, evaluate)
    check_handoffs(args.lean.resolve(strict=True))


if __name__ == "__main__":
    main()
