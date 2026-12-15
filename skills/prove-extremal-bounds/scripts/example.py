"""Compare cycle constructions with a counting bound and its fractional optimum."""

from fractions import Fraction
from itertools import combinations
import json


def cycle(n):
    if n < 3:
        raise ValueError("A simple cycle needs at least three vertices.")
    edges = [(v, (v + 1) % n) for v in range(n)]

    def legal(chosen):
        return all(u not in chosen or v not in chosen for u, v in edges)

    optimum = max(size for size in range(n + 1)
                  if any(legal(chosen) for chosen in combinations(range(n), size)))
    even = list(range(0, n, 2))
    bound = Fraction(len(edges), 2)
    construction = even[:n // 2]
    return dict(n=n, fractional=str(bound), upper=bound.numerator // bound.denominator,
                optimum=optimum, construction=construction, legal=legal(construction),
                all_even_legal=legal(even))


if __name__ == "__main__":
    print(json.dumps([cycle(n) for n in range(3, 9)], sort_keys=True))
