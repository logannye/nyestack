"""Render a checked propositional proof for independent replay by Lean 4."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engineering-mode/scripts"))
import science


def atoms(expr):
    if isinstance(expr, str):
        yield expr
    else:
        for item in expr[1:]:
            yield from atoms(item)


def proposition(expr, names):
    if isinstance(expr, str):
        # Uniform substitution for proof-local atoms preserves the fixed theorem signature.
        return names.get(expr, "False")
    if expr == ["bottom"]:
        return "False"
    op, a, b = expr
    symbol = {"and": "∧", "or": "∨", "imp": "→"}[op]
    return f"({proposition(a, names)} {symbol} {proposition(b, names)})"


def term(proof, depth, names):
    """Only generated identifiers enter the terms. Syntax is checked before rendering."""
    op, *args = proof

    def child(index, extra=0):
        return term(args[index], depth + extra, names)

    if op == "hyp":
        return f"h{args[0]}"
    if op == "intro":
        return f"(fun h{depth} : {proposition(args[0], names)} => {child(1, 1)})"
    if op == "apply":
        return f"({child(0)} {child(1)})"
    if op == "pair":
        return f"(And.intro {child(0)} {child(1)})"
    if op in ("left", "right"):
        return f"(And.{op} {child(0)})"
    if op == "inl":
        return f"(@Or.inl _ {proposition(args[1], names)} {child(0)})"
    if op == "inr":
        return f"(@Or.inr {proposition(args[0], names)} _ {child(1)})"
    if op == "cases":
        return (f"(Or.elim {child(0)} (fun h{depth} => {child(1, 1)}) "
                f"(fun h{depth} => {child(2, 1)}))")
    if op == "absurd":
        return f"(show {proposition(args[1], names)} from False.elim {child(0)})"
    raise ValueError("unsupported proof rule")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    problem, digest = science.read(args.problem)
    evidence, proof_digest = science.read(args.evidence)
    report = science.replay("formalize-mathematics", problem, evidence)
    if report["status"] != "verified":
        raise ValueError(report["details"]["reason"])
    names = {}
    for expr in [*problem["premises"], problem["goal"]]:
        for atom in atoms(expr):
            names.setdefault(atom, f"p{len(names)}")
    hypotheses = [f"(h{i} : {proposition(expr, names)})" for i, expr in enumerate(problem["premises"])]
    goal = proposition(problem["goal"], names)
    body = term(evidence["proof"], len(hypotheses), names)
    binders = [f"({x} : Prop)" for x in names.values()] + hypotheses
    print(f"-- Problem SHA-256 {digest}\n-- Proof SHA-256 {proof_digest}")
    for atom, variable in names.items():
        print(f"-- {variable} denotes {atom}")
    print(f"theorem frozen_claim {' '.join(binders)} : {goal} :=\n  {body}")
    print("#print axioms frozen_claim")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RecursionError) as error:
        sys.exit(f"Cannot export theorem: {error}")
