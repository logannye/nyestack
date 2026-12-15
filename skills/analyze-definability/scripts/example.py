"""Test adjacency automorphisms and evaluate formulas with and without a named vertex."""

from itertools import permutations
import json


VERTICES = range(3)


def adjacent(x, y):
    return abs(x - y) == 1


def endpoint(x):
    return any(adjacent(x, y) and all(not adjacent(x, z) or z == y for z in VERTICES)
               for y in VERTICES)


def automorphisms(parameter):
    return [p for p in permutations(VERTICES)
            if (parameter is None or p[parameter] == parameter)
            and all(adjacent(x, y) == adjacent(p[x], p[y]) for x in VERTICES for y in VERTICES)]


def example(parameter):
    symmetries = automorphisms(parameter)
    return dict(parameter=parameter, automorphisms=symmetries,
                formula=[x for x in VERTICES if endpoint(x) and x != parameter],
                moves_zero=[p for p in symmetries if p[0] != 0])


if __name__ == "__main__":
    print(json.dumps([example(None), example(2)], sort_keys=True))
