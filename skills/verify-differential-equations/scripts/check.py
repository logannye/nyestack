"""Certify a polynomial approximation to -u'' = f on a bounded Dirichlet interval."""

from science import array, fields, rational


def coefficients(values, path, low=1, high=17):
    return [rational(x, f"{path}[{i}]")
            for i, x in enumerate(array(values, path, low, high))]


def evaluate(poly, x):
    result = 0
    for c in reversed(poly):
        result = result * x + c
    return result


def bound_on_cell(poly, a, b):
    """Compute a continuous absolute bound using rational interval Horner steps."""
    lo, hi = 0, 0
    for c in reversed(poly):
        products = (lo * a, lo * b, hi * a, hi * b)
        lo, hi = min(products) + c, max(products) + c
    return max(abs(lo), abs(hi))


def check(problem, evidence):
    fields(problem, "problem", "forcing", "domain", "boundary", "solution", "tolerance")
    fields(evidence, "evidence", "splits")
    f = coefficients(problem["forcing"], "forcing")
    v = coefficients(problem["solution"], "solution")
    a, b = coefficients(problem["domain"], "domain", 2, 2)
    left, right = coefficients(problem["boundary"], "boundary", 2, 2)
    tolerance = rational(problem["tolerance"], "tolerance")
    if a >= b or tolerance < 0:
        raise ValueError("require domain[0] < domain[1] and a nonnegative tolerance")

    edges = [a, *coefficients(evidence["splits"], "splits", 0, 64), b]
    cells = list(zip(edges, edges[1:]))
    if any(l >= r for l, r in cells):
        raise ValueError("use strictly increasing splits inside the open domain")

    boundary = max(abs(evaluate(v, a) - left), abs(evaluate(v, b) - right))
    residual = f + [0] * max(0, len(v) - 2 - len(f))
    for degree, c in enumerate(v[2:], 2):
        residual[degree - 2] += degree * (degree - 1) * c
    residual_bound = max(bound_on_cell(residual, lo, hi) for lo, hi in cells)
    stability = (b - a) ** 2 / 8
    bound = boundary + stability * residual_bound
    report = {"boundary_error": str(boundary), "residual_bound": str(residual_bound),
              "stability": str(stability), "uniform_bound": str(bound)}
    if bound <= tolerance:
        return "verified", report

    # Independently integrate the forcing and correct the endpoints with an affine term.
    primitive = [0, 0] + [-c / (k * (k - 1)) for k, c in enumerate(f, 2)]
    da, db = left - evaluate(primitive, a), right - evaluate(primitive, b)
    for x in edges + [(lo + hi) / 2 for lo, hi in cells]:
        target = evaluate(primitive, x) + da + (db - da) * (x - a) / (b - a)
        error = abs(target - evaluate(v, x))
        if error > tolerance:
            return "refuted", {**report, "reason": "point error exceeds tolerance",
                               "x": str(x), "error": str(error)}
    return "unresolved", {**report, "reason": "uniform bound too loose, tighten the residual"}
