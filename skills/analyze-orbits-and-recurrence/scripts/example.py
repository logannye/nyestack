"""Separate transient orbits from periodic points under doubling modulo a positive integer."""

import json


def orbit(n, start):
    if type(n) is not int or type(start) is not int or not 0 <= start < n:
        raise ValueError("Use a positive integer modulus and a residue between 0 and n-1")
    seen = {}
    x = start
    while x not in seen:
        seen[x] = len(seen)
        x = (2*x) % n
    path = list(seen)
    return dict(start=start, transient=path[:seen[x]], cycle=path[seen[x]:])


def classify(n):
    paths = [orbit(n, x) for x in range(n)]
    return dict(modulus=n, returning=[p["start"] for p in paths if not p["transient"]],
                hit_zero=[p["start"] for p in paths if 0 in p["cycle"]],
                witness=next((p for p in paths if 0 not in p["cycle"]), None))


if __name__ == "__main__":
    print(json.dumps([classify(n) for n in (8, 12)], sort_keys=True))
