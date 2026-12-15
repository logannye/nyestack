"""Compare fair bit triples with identical pair projections and different triple events."""

from collections import Counter
from fractions import Fraction
from itertools import combinations, product
import json


def law(outcomes):
    """Each row is equally likely, including repeated rows."""
    pairs = {}
    for i, j in combinations(range(3), 2):
        counts = Counter((bits[i], bits[j]) for bits in outcomes)
        pairs[f"{i}{j}"] = [str(Fraction(counts[pair], len(outcomes)))
                            for pair in product((0, 1), repeat=2)]
    p = Fraction(outcomes.count((0, 0, 0)), len(outcomes))
    return dict(pairs=pairs, all_zero=str(p))


if __name__ == "__main__":
    print(json.dumps({"independent": law(list(product((0, 1), repeat=3))),
                      "even": law([(x, y, x ^ y) for x, y in product((0, 1), repeat=2)]),
                      "odd": law([(x, y, 1 ^ x ^ y) for x, y in product((0, 1), repeat=2)])},
                     sort_keys=True))
