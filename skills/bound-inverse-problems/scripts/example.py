"""Sharp linear bounds for the intersection of a rational strip and the unit square."""

from fractions import Fraction
from itertools import combinations
import json


def bounds(row, datum, tolerance, target):
    """Return extremal (value, state) pairs or None for an empty intersection."""
    a, b = map(Fraction, row)
    u, v = map(Fraction, target)
    d, r = map(Fraction, (datum, tolerance))
    if r < 0:
        raise ValueError("Use a nonnegative error radius")
    planes = [(1, 0, 1), (-1, 0, 0), (0, 1, 1), (0, -1, 0),
              (a, b, d+r), (-a, -b, r-d)]
    feasible = []
    for (i, j, k), (l, m, n) in combinations(planes, 2):
        det = i*m - j*l
        if det == 0:
            continue
        x, y = Fraction(k*m - j*n, det), Fraction(i*n - k*l, det)
        if all(p*x + q*y <= limit for p, q, limit in planes):
            feasible.append((u*x + v*y, (x, y)))
    if not feasible:
        return None
    return min(feasible), max(feasible)


if __name__ == "__main__":
    print(json.dumps({"sum": bounds((1, 1), 1, 0, (1, 1)),
                      "x": bounds((1, 1), 1, 0, (1, 0))}, default=str, sort_keys=True))
