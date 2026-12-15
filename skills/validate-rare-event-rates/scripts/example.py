"""Check an exact constant time change for a two-state jump chain."""

from fractions import Fraction
import json


def clock(reference, accelerated):
    """Each pair contains the A to B and B to A rates, in that order."""
    a, b = map(Fraction, reference)
    x, y = map(Fraction, accelerated)
    if min(a, b, x, y) <= 0:
        raise ValueError("Specify two irreducible chains with positive rates")
    factor = x/a if x/a == y/b else None
    return dict(reference_a=b/(a+b), sampled_a=y/(x+y), reference_time=1/a,
                sampled_time=1/x, factor=factor, recovered_time=factor/x if factor else None)


if __name__ == "__main__":
    print(json.dumps({"uniform": clock((2, 3), (20, 30)),
                      "unequal": clock((2, 3), (20, 3))}, default=str, sort_keys=True))
