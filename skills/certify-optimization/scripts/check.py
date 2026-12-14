"""Verify exact certificates for max c·x subject to Ax ≤ b and x ≥ 0."""

from science import array, fields, rational


def vector(values, path, size):
    return [rational(x, f"{path}[{i}]") for i, x in enumerate(array(values, path, size, size))]


def dot(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def feasibility(x, matrix, limits, name):
    for i, component in enumerate(x):
        if component < 0:
            return f"evidence.{name}[{i}] must be nonnegative."
    for i, (row, limit) in enumerate(zip(matrix, limits, strict=True)):
        if dot(row, x) > limit:
            return f"evidence.{name} exceeds the allowed bound at row {i}."
    return None


def multipliers(y, matrix, target):
    for i, component in enumerate(y):
        if component < 0:
            return f"evidence.y[{i}] must be nonnegative."
    for j, column in enumerate(zip(*matrix, strict=True)):
        if dot(column, y) < target[j]:
            return f"Raise the weighted coefficient at column {j} to at least {target[j]}."
    return None


def check(problem, evidence):
    fields(problem, "problem", "A", "b", "c", "claim")
    m = len(array(problem["b"], "problem.b", 1, 24))
    n = len(array(problem["c"], "problem.c", 1, 24))
    b = vector(problem["b"], "problem.b", m)
    c = vector(problem["c"], "problem.c", n)
    matrix = [vector(row, f"problem.A[{i}]", n)
              for i, row in enumerate(array(problem["A"], "problem.A", m, m))]
    claim = problem["claim"]
    if claim == "infeasible":
        fields(evidence, "evidence", "y")
        y = vector(evidence["y"], "evidence.y", m)
        error = multipliers(y, matrix, [0] * n)
        if error:
            return "unresolved", {"reason": error}
        contradiction = dot(b, y)
        if contradiction >= 0:
            return "unresolved", {"reason": "Supply multipliers with strictly negative b·y."}
        return "verified", {"result": "infeasible", "contradiction": str(contradiction)}
    if claim == "unbounded":
        fields(evidence, "evidence", "x", "direction")
        x = vector(evidence["x"], "evidence.x", n)
        d = vector(evidence["direction"], "evidence.direction", n)
        error = feasibility(x, matrix, b, "x") or feasibility(d, matrix, [0] * m, "direction")
        if error:
            return "unresolved", {"reason": error}
        gain = dot(c, d)
        if gain <= 0:
            return "unresolved", {"reason": "Supply a direction with strictly positive objective gain."}
        return "verified", {"result": "unbounded", "gain": str(gain)}

    fields(claim, "problem.claim", "optimum")
    target = rational(claim["optimum"], "problem.claim.optimum")
    fields(evidence, "evidence", "x", "y")
    x = vector(evidence["x"], "evidence.x", n)
    y = vector(evidence["y"], "evidence.y", m)
    p_error = feasibility(x, matrix, b, "x")
    d_error = multipliers(y, matrix, c)
    lower, upper = dot(c, x), dot(b, y)
    bounds = {}
    if not p_error:
        bounds["lower"] = str(lower)
    if not d_error:
        bounds["upper"] = str(upper)
    if (not p_error and target < lower) or (not d_error and target > upper):
        return "refuted", dict(bounds, reason="A valid bound excludes the proposed optimum.")
    if p_error or d_error:
        return "unresolved", dict(bounds, reason=p_error or d_error)
    if lower != upper:
        return "unresolved", dict(bounds, reason="Bounds differ. Improve the primal or dual certificate.")
    return "verified", dict(bounds, result="optimal", optimum=str(target))
