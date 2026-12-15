"""Compute exact integer norms of approximants without rounding square roots."""

import json
from math import gcd


def norm(p, q, radicand):
    return p * p - radicand * q * q


def approximants(count):
    p, q = 1, 1
    for _ in range(count):
        yield dict(p=p, q=q, norm=norm(p, q, 2), gcd=gcd(p, q))
        p, q = p + 2 * q, p + q


if __name__ == "__main__":
    print(json.dumps({
        "sqrt_two": list(approximants(8)),
        "sqrt_four_at_two": norm(2, 1, 4),
    }, sort_keys=True))
