"""Decompose a residue sum and compare fixed and moving moduli."""

import json


def estimate(length, modulus):
    if length < 0 or modulus < 2:
        raise ValueError("use a nonnegative length and a modulus of at least two")
    blocks, tail = divmod(length, modulus)
    main = length * (modulus - 1)
    total = blocks * modulus * (modulus - 1) + tail * (tail - 1)
    return dict(length=length, modulus=modulus, total=total, main=main,
                error=total - main, bound=modulus**2 // 4)


if __name__ == "__main__":
    print(json.dumps([estimate(n, q) for n in (4, 6, 8, 10) for q in (4, 2 * n)],
                     sort_keys=True))
