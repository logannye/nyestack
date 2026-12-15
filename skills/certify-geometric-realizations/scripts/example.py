"""Check exact contact, containment and separation of four closed unit disks in [0,4]^2."""

from fractions import Fraction
from itertools import combinations
import json


def packing(centers):
    """Tangencies are allowed and disk interiors must be pairwise disjoint."""
    if len(centers) != 4 or any(len(v) != 2 for v in centers):
        raise ValueError("Supply exactly four ordered pairs")
    if any(type(c) not in (int, Fraction) for v in centers for c in v):
        raise ValueError("Use integer or Fraction coordinates to keep squared gaps exact")
    outside = [i for i, v in enumerate(centers) if any(c < 1 or c > 3 for c in v)]
    gaps = {}
    for i, j in combinations(range(4), 2):
        x, y = centers[i]
        u, v = centers[j]
        gaps[i, j] = (x-u)**2 + (y-v)**2 - 4
    least = min(gaps.values())
    return dict(outside=outside, overlaps=[edge for edge, gap in gaps.items() if gap < 0],
                contacts=[edge for edge, gap in gaps.items() if gap == 0],
                least_squared_gap=str(least), feasible=not outside and least >= 0)


if __name__ == "__main__":
    shift = Fraction(1, 10**12)
    fixed = [(1, 1), (3, 1), (1, 3)]
    print(json.dumps({"touch": packing(fixed + [(3, 3)]),
                      "inward": packing(fixed + [(3-shift, 3)]),
                      "outward": packing(fixed + [(3+shift, 3)])}, sort_keys=True))
