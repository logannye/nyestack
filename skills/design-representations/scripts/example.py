"""Count unavoidable turn errors for the best deterministic lookup on a uniform grid."""

from collections import Counter, defaultdict
from itertools import permutations, product
import json


def signed_turn(a, b, c):
    area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    return (area > 0) - (area < 0)


def distances(a, b, c):
    return tuple((x - u)**2 + (y - v)**2 for (x, y), (u, v) in [(a, b), (b, c), (c, a)])


def evaluate():
    counts = defaultdict(Counter)
    repaired = defaultdict(Counter)
    labels = Counter()
    for points in permutations(product(range(3), repeat=2), 3):
        key = distances(*points)
        label = signed_turn(*points)
        labels[label] += 1
        counts[key][label] += 1
        (x, y), (u, v), (s, t) = points
        cross = (u - x) * (t - v) - (v - y) * (s - u)
        orientation = (cross > 0) - (cross < 0)
        repaired[key, orientation][label] += 1

    def misses(groups):
        return sum(sum(row.values()) - max(row.values()) for row in groups.values())

    return dict(total=sum(labels.values()), straight=labels[0], distance_errors=misses(counts),
                with_orientation_errors=misses(repaired),
                collision=[[(0, 1), (1, 1), (1, y)] for y in (2, 0)])


if __name__ == "__main__":
    print(json.dumps(evaluate(), sort_keys=True))
