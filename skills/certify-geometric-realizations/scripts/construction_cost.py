"""Check two labeled polygon boundaries and the cost of one exact construction."""

from itertools import combinations
import json


def turn(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def meet(a, b, c, d):
    """Closed segments meet if projections overlap and neither line strictly separates."""
    for i in (0, 1):
        if (max(a[i], b[i]) < min(c[i], d[i]) or max(c[i], d[i]) < min(a[i], b[i])):
            return False
    return turn(a, b, c) * turn(a, b, d) <= 0 and turn(c, d, a) * turn(c, d, b) <= 0


def simple(points):
    """Input omits the repeated closing vertex. Reject overlaps at adjacent edges too."""
    n = len(points)
    if any(len(p) != 2 or any(type(v) is not int for v in p) for p in points):
        raise ValueError("Use integer coordinate pairs for the exact orientation test.")
    if n < 3 or len(set(map(tuple, points))) != n:
        return False
    for i, j in combinations(range(n), 2):
        if (j - i) in (1, n - 1):
            continue
        if meet(points[i], points[(i + 1) % n], points[j], points[(j + 1) % n]):
            return False
    for i, b in enumerate(points):
        a, c = points[i - 1], points[(i + 1) % n]
        if turn(a, b, c) == 0 and sum((x - y) * (z - y) for x, y, z in zip(a, b, c)) > 0:
            return False
    return True


def construct(swaps, second="BAE"):
    """Swap neighboring vertices of the first cycle. Both cycles must draw the edge AB."""
    coords = {"A": (0, 0), "B": (2, 0), "C": (0, 2), "D": (2, 2), "E": (1, -2), "F": (1, -1)}
    order = list("ABCD")
    for i in swaps:
        if type(i) is not int or i not in range(len(order) - 1):
            raise ValueError("Use the left index of each linear adjacent swap, 0 through 2.")
        order[i], order[i + 1] = order[i + 1], order[i]
    if second not in ("BAE", "BFAE"):
        raise ValueError("Specify the straight edge B-A or the detour B-F-A on the second boundary.")
    polygons = [order, list(second)]
    simple_both = all(simple([coords[k] for k in cycle]) for cycle in polygons)
    common = all(abs(cycle.index("A") - cycle.index("B")) in (1, len(cycle) - 1)
                 for cycle in polygons)
    return {"order": "".join(order), "simple": simple_both, "shared_AB": common,
            "cost": len(swaps), "accepted": simple_both and common and len(swaps) <= 1}


def example():
    return {"cheap_crossing": construct([]), "slow_simple": construct([0, 0, 2]),
            "missing_edge": construct([2], "BFAE"), "fast_simple": construct([2])}


if __name__ == "__main__":
    print(json.dumps(example()))
