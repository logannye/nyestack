"""Exact phase-query probabilities and independent repetition costs."""

from fractions import Fraction
from itertools import product
import json
from math import comb


def parity_probabilities(bits):
    if len(bits) != 2 or any(bit not in (0, 1) for bit in bits):
        raise ValueError("supply exactly two binary phase labels")
    left, right = (1 - 2 * bit for bit in bits)
    return [Fraction(value, 2)**2 for value in (left + right, left - right)]


def majority(runs, error, *, preparation, oracle, readout, aggregation):
    """One phase query and one final Hadamard per independent run."""
    if type(runs) is not int or runs < 1 or runs % 2 == 0:
        raise ValueError("use a positive odd repetition count")
    if not isinstance(error, Fraction) or not 0 <= error <= 1:
        raise ValueError("supply the exact probability as a Fraction in [0,1]")
    costs = (preparation, oracle, readout, aggregation)
    if any(c is not None and (type(c) is not int or c < 0) for c in costs):
        raise ValueError("use nonnegative integer work units or None for unknown")
    failure = sum(comb(runs, k) * error**k * (1 - error)**(runs - k)
                  for k in range(runs // 2 + 1, runs + 1))
    total = None
    if None not in costs:
        total = runs * (preparation + oracle + 1 + readout) + aggregation
    return dict(queries=runs, failure=str(failure), work=total)


def example():
    table = {"".join(map(str, pair)): list(map(str, parity_probabilities(pair)))
             for pair in product(range(2), repeat=2)}
    costs = dict(preparation=1, readout=1, aggregation=2)
    return dict(exact=table, relative=majority(3, Fraction(1, 4), oracle=None, **costs),
                priced=majority(3, Fraction(1, 4), oracle=20, **costs))


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
