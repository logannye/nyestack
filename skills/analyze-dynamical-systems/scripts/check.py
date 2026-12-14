"""Check a common quadratic Lyapunov function over a finite family of linear maps."""

from fractions import Fraction
from math import lcm

from science import array, fields, rational


def matrix(data, path, n):
    rows = array(data, path, n, n)
    result = []
    denominator = 1
    for i, row in enumerate(rows):
        values = array(row, f"{path}[{i}]", n, n)
        entries = [rational(x, f"{path}[{i}][{j}]") for j, x in enumerate(values)]
        denominator = lcm(denominator, *(x.denominator for x in entries))
        if denominator >= 10 ** 32:
            raise ValueError(f"{path} requires a common denominator with at most 32 digits")
        result.append(entries)
    return result


def transpose(m):
    return [list(row) for row in zip(*m)]


def product(a, b):
    columns = transpose(b)
    return [[sum(x * y for x, y in zip(row, col)) for col in columns] for row in a]


def trace(m):
    return sum(row[i] for i, row in enumerate(m))


def positive_determinant(m):
    """Return the determinant only after checking every symmetric elimination pivot."""
    determinant = Fraction(1)
    while m:
        pivot = m[0][0]
        if pivot <= 0:
            return None
        determinant *= pivot
        m = [[x - row[0] * y / pivot for x, y in zip(row[1:], m[0][1:])]
             for row in m[1:]]
    return determinant


def check(problem, evidence):
    fields(problem, "problem", "time", "matrices")
    fields(evidence, "evidence", "metric")
    if problem["time"] not in ("discrete", "continuous"):
        raise ValueError("time must be discrete or continuous")
    data = array(problem["matrices"], "matrices", 1, 16)
    n = len(array(data[0], "matrices[0]", 1, 8))
    maps = [matrix(m, f"matrices[{i}]", n) for i, m in enumerate(data)]
    p = matrix(evidence["metric"], "metric", n)
    if p != transpose(p) or positive_determinant(p) is None:
        return "unresolved", {"reason": "supply a symmetric positive definite metric"}
    rates = []
    for i, a in enumerate(maps):
        pa = product(p, a)
        if problem["time"] == "discrete":
            image = product(transpose(a), pa)
            loss = [[x - y for x, y in zip(r, s)] for r, s in zip(p, image)]
        else:
            loss = [[-x - y for x, y in zip(r, s)] for r, s in zip(pa, transpose(pa))]
        determinant = positive_determinant(loss)
        if determinant is None:
            return "unresolved", {"reason": "strict energy loss fails in this metric",
                                  "mode": i}
        rates.append(determinant / (trace(loss) ** (n - 1) * trace(p)))
    return "verified", {"time": problem["time"], "modes": len(maps),
                        "energy_decay_lower": str(min(rates))}
