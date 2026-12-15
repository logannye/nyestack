"""Distinguish connected graphs with equal Euler characteristic by their local valences."""

from collections import Counter
import json


def invariants(edges):
    """The examples are finite simple graphs with an edge list and no isolated points."""
    degree = Counter(vertex for edge in edges for vertex in edge)
    return dict(euler=len(degree)-len(edges),
                exceptional_valences=sorted(k for k in degree.values() if k != 2))


def graphs():
    bow = [(0, 1), (1, 2), (2, 0), (0, 3), (3, 4), (4, 0)]
    theta = [(x, y) for x in (0, 1) for y in (2, 3, 4)]
    return {"bow": bow, "subdivided": [(0, 5), (5, 1)] + bow[1:], "theta": theta}


if __name__ == "__main__":
    print(json.dumps({name: invariants(edges) for name, edges in graphs().items()}, sort_keys=True))
