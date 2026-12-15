"""Compare rational and geometric roots in the fibers of x squared over two prime fields."""

import json


def fiber(p, t):
    """The only primes in this exercise are 2 and 5."""
    if type(p) is not int or p not in (2, 5) or type(t) is not int or not 0 <= t < p:
        raise ValueError("Use p in {2, 5} and the least nonnegative representative t < p")
    rational = [x for x in range(p) if x*x % p == t]
    # A repeated root of this monic quadratic is unique and rational for these fields.
    multiple = [x for x in rational if 2*x % p == 0]
    return dict(p=p, t=t, rational=rational, repeated=multiple,
                geometric_distinct=1 if multiple else 2)


if __name__ == "__main__":
    print(json.dumps([fiber(p, t) for p in (5, 2) for t in range(p)], sort_keys=True))
