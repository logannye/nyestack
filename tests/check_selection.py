"""Check exact sharded selection and compare the Python observer on a finite domain."""

import argparse
from itertools import product
from pathlib import Path
from runpy import run_path
import subprocess


SKILL = Path(__file__).resolve().parents[1] / "skills/design-algorithms"
COMMIT = "f72c35b3f637c8c6571d353742168ab66cc22c00"
CLAIM = "byScore tieScore 0 1 = true"
STATEMENTS = """
open Selection
def tieScore (_ : Nat) : Int := 4
example (α : Type) (better : α → α → Bool) (shard : α → Nat) (xs : List α) (k : Nat) (x : α) :
    x ∈ xs → wins better xs k x = true → x ∈ forwarded better shard xs k :=
  survives better shard xs k x
example (α : Type) (better : α → α → Bool) (shard : α → Nat) (xs : List α) (k : Nat) :
    k ≤ xs.length → (∀ x ∈ xs.take k, wins better xs k x = true) →
    (forwarded better shard xs k).take k = xs.take k := preserve better shard xs k
example : wins (byScore Int.ofNat) [0, 1] 1 1 = true ∧
    forwarded (byScore (fun i => Int.ofNat (i / 2))) (fun _ => 0) [0, 1] 1 = [0] := bucket_loss
""" + f"example : {CLAIM} := by decide\n"

# Each output contains the exact retained IDs in global order and the first k of those.
TABLE = """
#eval show IO Unit from do
  for n in [:256] do
    let score := fun i => Int.ofNat (n / 4^(3-i) % 4)
    let order := byScore score
    let ids := (List.range 4).mergeSort order
    for mask in [:16] do
      let shard := fun i => if mask.testBit i then 1 else 0
      for k in [1:5] do
        let sent := forwarded order shard ids k
        IO.println s!"R {n} {mask} {k} {sent} {sent.take k}"
"""


def run(lean, source, expected=0, table=""):
    result = subprocess.run([lean, "-DwarningAsError=true", "--stdin"], input=source + STATEMENTS + table,
                            encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    if result.returncode != expected:
        raise ValueError(f"Selection.lean expected Lean exit {expected}: {result.stdout[:1800]}")
    return result.stdout


def compare(output):
    check = run_path(str(SKILL / "scripts/check.py"))["check"]
    pair = {"scores": [0, 1], "shards": [[0, 1]], "tie": "id-asc", "k": 1}
    try:
        check(pair, {"sent": [[0]], "result": [0]})
    except ValueError as exc:
        if "omitted better ID 1" not in str(exc):
            raise
    else:
        raise ValueError("Python missed Selection.bucket_loss. Check local selection before reranking.")
    check(pair, {"sent": [[1]], "result": [1]})
    rows = iter(line for line in output.splitlines() if line.startswith("R "))
    for n, scores in enumerate(product(range(4), repeat=4)):
        ids = sorted(range(4), key=lambda i: (-scores[i], i))
        for mask in range(16):
            shards = [[i for i in range(4) if (mask >> i) & 1 == s] for s in (0, 1)]
            for k in range(1, 5):
                local = [[i for i in ids if i in shard][:k] for shard in shards]
                sent = [i for i in ids if any(i in part for part in local)]
                expected = f"R {n} {mask} {k} {sent} {ids[:k]}"
                if next(rows, None) != expected:
                    raise ValueError(f"Review the shard map, score order and cutoff. Expected {expected}")
                policy = {"scores": list(scores), "shards": shards, "tie": "id-asc", "k": k}
                facts = {"sent": local, "result": ids[:k]}
                if check(policy, facts)["transferred"] != len(sent):
                    raise ValueError(f"Review the Python transfer count for {expected}")
    if next(rows, None) is not None:
        raise ValueError("Unexpected extra Lean selection results")
    print("16,384 exact selection cases agreed across Lean, reference sorting and Python observation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    args = parser.parse_args()
    if not args.lean.is_absolute():
        parser.error("Pass the absolute path to the pinned Lean binary")
    lean = args.lean.resolve(strict=True)
    version = subprocess.check_output([lean, "--version"], timeout=15, text=True)
    if "version 4.29.1," not in version or f"commit {COMMIT}," not in version:
        raise ValueError(f"Expected Lean 4.29.1 at {COMMIT}, got {version}")
    source = (SKILL / "references/Selection.lean").read_text(encoding="utf-8")
    if source.count("a < b") != 1:
        raise ValueError("Selection.lean must have one tie comparison for this control")
    run(lean, source.replace("a < b", "b > a"))
    rejection = run(lean, source.replace("a < b", "b < a"), 1)
    if f"proved that the proposition {CLAIM} is false" not in " ".join(rejection.split()):
        raise ValueError(f"Reversed tie order did not refute {CLAIM}. Review the control.")
    output = run(lean, source, table=TABLE)
    for name, report in (("survives", "depends on axioms: [propext, Quot.sound]"),
                         ("preserve", "depends on axioms: [propext, Quot.sound]"),
                         ("bucket_loss", "does not depend on any axioms")):
        if output.splitlines().count(f"'Selection.{name}' {report}") != 1:
            raise ValueError(f"Review Selection.{name} and restore its expected axiom report")
    print("Lean checked 3 selection theorems, accepted equivalent tie order and rejected reversed ties")
    compare(output)


if __name__ == "__main__":
    main()
