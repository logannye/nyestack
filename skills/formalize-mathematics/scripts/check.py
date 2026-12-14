"""Replay propositional natural deduction or a Boolean countermodel."""

import re

from science import array, fields, integer

MAX_PREMISES = 64
MAX_DEPTH = 40
ARITIES = {"hyp": 1, "intro": 2, "apply": 2, "pair": 2, "left": 1, "right": 1,
           "inl": 2, "inr": 2, "cases": 3, "absurd": 2}


class Inapplicable(Exception):
    """A proposed inference does not follow from the cited formulas."""


def formula(value, path, depth=0):
    if depth > MAX_DEPTH:
        raise ValueError(f"{path}: limit the formula to depth 40")
    if isinstance(value, str) and re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,31}", value):
        return value
    if value == ["bottom"]:
        return value
    array(value, path, 3, 3)
    if value[0] not in ("imp", "and", "or"):
        raise ValueError(f"{path}[0]: use one of 'imp', 'and', 'or' as the binary connective")
    formula(value[1], path + "[1]", depth + 1)
    formula(value[2], path + "[2]", depth + 1)
    return value


def atoms(prop):
    if isinstance(prop, str):
        yield prop
    else:
        for child in prop[1:]:
            yield from atoms(child)


def evaluate(prop, assignment):
    if isinstance(prop, str):
        return assignment[prop]
    if prop == ["bottom"]:
        return False
    op, left, right = prop
    a = evaluate(left, assignment)
    b = evaluate(right, assignment)
    if op == "and":
        return a and b
    if op == "or":
        return a or b
    return not a or b


def countermodel(premises, goal, assignment):
    names = sorted({name for p in (*premises, goal) for name in atoms(p)})
    fields(assignment, "counterexample", *names)
    if any(type(b) is not bool for b in assignment.values()):
        raise ValueError("counterexample: give each atom a JSON boolean")
    for i, premise in enumerate(premises):
        if not evaluate(premise, assignment):
            return "unresolved", {"reason": f"counterexample must satisfy premises[{i}]"}
    if evaluate(goal, assignment):
        return "unresolved", {"reason": "counterexample must falsify the goal"}
    return "refuted", {"reason": "all premises true and goal false", "counterexample": assignment}


def operands(proposition, connective, path):
    if not isinstance(proposition, list) or proposition[0] != connective:
        raise Inapplicable(f"{path}: supply a derivation of {connective}")
    return proposition[1:]


def derive(term, context, path="proof", depth=0):
    """Synthesize the conclusion. Each recursive call has its own immutable context."""
    if depth > MAX_DEPTH:
        raise ValueError(f"{path}: limit proof depth to {MAX_DEPTH}")
    array(term, path, 2, 4)
    op = term[0]
    if not isinstance(op, str) or op not in ARITIES or ARITIES[op] != len(term) - 1:
        raise ValueError(f"{path}: use a documented proof rule with its exact number of arguments")

    def child(i, ctx=context):
        return derive(term[i], ctx, f"{path}[{i}]", depth + 1)

    if op == "hyp":
        index = integer(term[1], path + "[1]", 0, MAX_PREMISES + MAX_DEPTH - 1)
        if index >= len(context):
            raise Inapplicable(f"{path}: hypothesis {index} is outside this branch")
        return context[index]
    if op == "intro":
        assumption = formula(term[1], path + "[1]")
        return ["imp", assumption, child(2, (*context, assumption))]
    if op == "apply":
        antecedent, conclusion = operands(child(1), "imp", path + "[1]")
        if child(2) != antecedent:
            raise Inapplicable(f"{path}[2]: derive the exact antecedent of the implication")
        return conclusion
    if op == "pair":
        return ["and", child(1), child(2)]
    if op in ("left", "right"):
        a, b = operands(child(1), "and", path + "[1]")
        return a if op == "left" else b
    if op == "inl":
        return ["or", child(1), formula(term[2], path + "[2]")]
    if op == "inr":
        return ["or", formula(term[1], path + "[1]"), child(2)]
    if op == "cases":
        left, right = operands(child(1), "or", path + "[1]")
        first = child(2, (*context, left))
        second = child(3, (*context, right))
        if first != second:
            raise Inapplicable(f"{path}: both cases must prove exactly the same conclusion")
        return first
    if child(1) != ["bottom"]:
        raise Inapplicable(f"{path}[1]: absurd needs a derivation of bottom")
    return formula(term[2], path + "[2]")


def check(problem, evidence):
    fields(problem, "problem", "premises", "goal")
    premises = tuple(formula(p, f"premises[{i}]")
                     for i, p in enumerate(array(problem["premises"], "premises", 0, MAX_PREMISES)))
    goal = formula(problem["goal"], "goal")
    if isinstance(evidence, dict) and "counterexample" in evidence:
        fields(evidence, "evidence", "counterexample")
        return countermodel(premises, goal, evidence["counterexample"])
    fields(evidence, "evidence", "proof")
    try:
        conclusion = derive(evidence["proof"], premises)
    except Inapplicable as exc:
        return "unresolved", {"reason": str(exc)}
    if conclusion != goal:
        return "unresolved", {"reason": "proof must derive the exact frozen goal"}
    return "verified", {"logic": "intuitionistic propositional", "premise_count": len(premises)}
