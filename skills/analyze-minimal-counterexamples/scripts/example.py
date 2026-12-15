"""Check which graceful labelings survive appending the new maximum at the right end."""

from itertools import permutations
import json


def graceful(path):
    n = len(path)
    differences = [abs(a - b) for a, b in zip(path, path[1:])]
    return sorted(path) == list(range(n)) and sorted(differences) == list(range(1, n))


def extensions(n):
    paths = [p for p in permutations(range(n)) if graceful(p)]
    feasible = [p for p in paths if graceful((*p, n))]
    return dict(vertices=n, graceful=len(paths), extendable=len(feasible),
                violations=[p for p in paths if (p[-1] == 0) != (p in feasible)])


def example():
    old = (0, 2, 1)
    fixed = (*old, 3)
    repaired = (0, 3, 1, 2)
    return dict(paths=[extensions(n) for n in range(2, 7)],
                witnesses=[dict(labels=p, graceful=graceful(p)) for p in (old, fixed, repaired)])


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
