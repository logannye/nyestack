"""Synthesize a quadratic that takes the negative of its value under the Fibonacci update, using exact coefficients."""

from itertools import product
import json
from math import gcd


def value(q, a, b):
    x, y, z = q
    return x*a*a + y*a*b + z*b*b


def negates_value(q, a, b):
    return value(q, b, a + b) == -value(q, a, b)


def coefficient_defect(q):
    # Coefficients of Q(b, a+b) + Q(a, b) in the order a², ab, b².
    x, y, z = q
    return x + z, 2*y + 2*z, x + y + 2*z


def search(bound):
    for q in product(range(-bound, bound + 1), repeat=3):
        if gcd(*q) == 1 and next(c for c in q if c) > 0 and negates_value(q, 0, 1):
            yield {"coefficients": q, "passes_second": negates_value(q, 1, 1),
                   "defect": coefficient_defect(q)}


if __name__ == "__main__":
    print(json.dumps(list(search(2))))
