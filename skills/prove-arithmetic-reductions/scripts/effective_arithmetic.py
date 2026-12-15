"""Produce a compact exceptional range and certified comparisons with square roots."""

import json
from math import isqrt


def cutoff(limit):
    if type(limit) is not int or limit < 0:
        raise ValueError("use a nonnegative integer limit")
    return isqrt(limit)


def compare_root(d, p, q):
    """Compare the positive root with p/q. The reported interval is scaled by 2**bits."""
    if any(type(x) is not int for x in (d, p, q)) or d < 1 or p < 0 or q < 1:
        raise ValueError("require integers d >= 1, p >= 0 and q >= 1")
    if p*p == d*q*q:
        return dict(sign=0, bits=0)
    bits = (q*q*(d+1) + p*q).bit_length()
    lower = isqrt(d << (2 * bits))
    if lower*q > p << bits:
        sign = 1
    elif (lower+1)*q < p << bits:
        sign = -1
    else:
        raise ArithmeticError("the separation bound did not isolate the sign")
    return dict(sign=sign, bits=bits, lower=lower, upper=lower+1)


def example():
    return dict(last=cutoff(1 << 40), close=compare_root(2, 99, 70),
                equal=compare_root(4, 6, 3))


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
