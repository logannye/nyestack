"""Exact logical X probabilities for a three-qubit repetition code."""

from fractions import Fraction
import json


def syndrome(mask):
    return (mask ^ (mask >> 1)) & 3


def decode(law):
    """law gives the probabilities of the eight physical X masks in integer order."""
    if (len(law) != 8 or any(type(p) not in (int, Fraction) or p < 0 for p in law)
            or sum(law) != 1):
        raise ValueError("supply eight nonnegative rational probabilities summing to one")
    corrections = {syndrome(mask): mask for mask in (0, 1, 2, 4)}
    by_syndrome = {}
    logical_x = 0
    for mask, probability in enumerate(law):
        if not probability:
            continue
        result = syndrome(mask)
        by_syndrome.setdefault(result, []).append(mask)
        residual = mask ^ corrections[result]
        if residual == 7:
            logical_x += probability
    return dict(logical_x=str(logical_x), logical_identity=str(1 - logical_x),
                conflicts=[pair for pair in by_syndrome.values() if len(pair) > 1])


def independent(p):
    if type(p) not in (int, Fraction) or not 0 <= p <= 1:
        raise ValueError("supply a rational probability")
    return decode([p**m.bit_count() * (1-p)**(3-m.bit_count()) for m in range(8)])


def example():
    p = Fraction(1, 10)
    return dict(restricted=decode([1-3*p, p, p, 0, p, 0, 0, 0]),
                collision=decode([0, 0, 0, p, 1-p, 0, 0, 0]),
                independent=independent(p), correlated=decode([1-p] + [0]*6 + [p]))


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
