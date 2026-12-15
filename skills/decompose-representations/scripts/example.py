"""Enumerate stable lines of the coordinate swap over two prime fields."""

from itertools import product
import json


def analyze(p):
    if p not in (2, 3):
        raise ValueError("this illustration uses F2 and F3")
    plane = list(product(range(p), repeat=2))
    lines = {frozenset((t * x % p, t * y % p) for t in range(p))
             for x, y in plane if (x, y) != (0, 0)}
    stable = [line for line in lines if all((y, x) in line for x, y in line)]
    # Two distinct lines in the plane are complementary.
    return dict(characteristic=p, invariant_lines=sorted(sorted(line) for line in stable),
                splits_into_lines=len(stable) >= 2,
                swap_fixed=sum(x == y for x, y in plane), identity_fixed=len(plane),
                swap_trace=0, identity_trace=2 % p)


if __name__ == "__main__":
    print(json.dumps([analyze(p) for p in (2, 3)], sort_keys=True))
