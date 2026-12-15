"""Compare signed inclusion-exclusion truncations with an exact prime count."""

from itertools import combinations
import json
from math import isqrt, prod


SMALL_PRIMES = (2, 3, 5, 7)


def report(upper):
    if upper < 11:
        raise ValueError("the interval starts at 11")
    running = 0
    truncations = []
    for order in range(len(SMALL_PRIMES) + 1):
        for subset in combinations(SMALL_PRIMES, order):
            d = prod(subset)
            running += (-1)**order * (upper // d - 10 // d)
        truncations.append(running)
    primes = sum(all(n % d for d in range(2, isqrt(n) + 1)) for n in range(11, upper + 1))
    return dict(upper=upper, truncations=truncations, survivors=running, primes=primes)


if __name__ == "__main__":
    print(json.dumps([report(120), report(121)], sort_keys=True))
