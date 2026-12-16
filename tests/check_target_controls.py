"""Distinguish a changed proof, a changed subject, a hidden assumption and a missing dependency."""

import argparse
import json
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
FORMAL = run_path(str(ROOT / "skills/engineering-mode/scripts/formal.py"))


def reject(reason, action):
    try:
        action()
    except ValueError as exc:
        if reason in str(exc):
            print(f"Held {reason}")
            return
        raise
    raise ValueError(f"Expected rejection for {reason}")


def check(lean):
    runner = FORMAL["Runner"](lean)
    path = "skills/verify-contracts/references/lean/Reserve.lean"
    expected = json.loads((ROOT / FORMAL["TARGETS"]).read_bytes())["modules"][path]["exports"]
    data = (ROOT / path).read_text()
    alt = data[:data.index("  unfold reserve")] + """  by_cases fits : requested ≤ free
  · simp [reserve, fits]
    omega
  · simp [reserve, fits]
"""
    result, _ = runner.module(alt.encode(), {}, path)
    FORMAL["compare"](path, expected, result)
    print("Accepted the same statement proved by unfolding and splitting the decision")
    # Both versions compile and reference the same identifier. Their meanings differ.
    original = b"def Carrier := Nat\ntheorem inhabited : Nonempty Carrier := by unfold Carrier; exact \xe2\x9f\xa80\xe2\x9f\xa9\n"
    left, _ = runner.module(original, {}, "before")
    right, _ = runner.module(original.replace(b"Nat", b"Int"), {}, "after")
    reject("#Carrier", lambda: FORMAL["compare"]("subject", left, right))
    root = b"import Middle\ntheorem answer : True := link\n"
    middle = b"import Leaf\ntheorem link : True := fact\n"
    good = {"Leaf": b"theorem fact : True := by decide\n", "Middle": middle}
    bad = {**good, "Leaf": b"axiom fact : True\n"}
    answer, _ = runner.module(root, good, "normal")
    if "answer" not in answer:
        raise ValueError("missing ordinary imported theorem")
    reject("unsupported axiom", lambda: runner.module(root, bad, "hidden"))
    reject("missing or cyclic", lambda: runner.module(root, {"Middle": middle}, "absent"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    check(parser.parse_args().lean)
