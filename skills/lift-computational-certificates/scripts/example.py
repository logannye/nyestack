"""Check a proposed five-cycle witness and independently enumerate two-colorings."""

from itertools import combinations
import json


def avoiding(n):
    edges = {e: i for i, e in enumerate(combinations(range(n), 2))}
    masks = [sum(1 << edges[e] for e in combinations(triple, 2))
             for triple in combinations(range(n), 3)]
    return sum(all(g & m not in (0, m) for m in masks) for g in range(1 << len(edges)))


def violation(n, colored):
    return next((t for t in combinations(range(n), 3)
                 if len({edge in colored for edge in combinations(t, 2)}) == 1), None)


if __name__ == "__main__":
    cycle = {(0, 1), (1, 2), (2, 3), (3, 4), (0, 4)}
    print(json.dumps({"avoiding": [avoiding(n) for n in range(7)],
                      "cycle_violation": violation(5, cycle),
                      "damaged_violation": violation(5, cycle - {(0, 4)})}))
