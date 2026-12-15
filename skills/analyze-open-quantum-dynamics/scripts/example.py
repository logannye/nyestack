"""Two random Pauli Z kicks separated by equal time intervals."""

from fractions import Fraction
from itertools import product
import json


def two_kicks(weights):
    """weights gives the joint law of the two bits in 00,01,10,11 order."""
    if (len(weights) != 4 or any(type(p) not in (int, Fraction) or p < 0 for p in weights)
            or sum(weights) != 1):
        raise ValueError("supply four nonnegative rational probabilities summing to one")
    outcomes = list(zip(product((0, 1), repeat=2), weights))

    def visibility(parity):
        return sum((-1)**parity(a, b) * p for (a, b), p in outcomes)

    early = visibility(lambda a, b: a)
    late = visibility(lambda a, b: a ^ b)
    reset = visibility(lambda a, b: b)
    # A new |+> after the first kick probes the second sign alone.
    return dict(coherences=[str(early), str(late)], reset_x=str(reset),
                revival=abs(late) > abs(early),
                cp_divisible_samples=abs(late) <= abs(early),
                constant_rate_fit=0 < early <= 1 and late == early**2)


def example():
    return dict(independent=two_kicks([Fraction(n, 16) for n in (9, 3, 3, 1)]),
                hidden_memory=two_kicks([Fraction(n, 16) for n in (10, 2, 4, 0)]),
                repeated=two_kicks([Fraction(3, 4), 0, 0, Fraction(1, 4)]))


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
