"""Compare two exhaustions of the positive quadrant for a sparse double series."""

from fractions import Fraction
import json


def rectangle(rows, columns, ratio):
    """Each row i, indexed from 1, has weights q^(i-1) and -q^(i-1) in columns i and i+1."""
    return sum((ratio**(i-1) * ((j == i) - (j == i+1))
                for i in range(1, rows+1) for j in range(1, columns+1)), Fraction())


def samples(q):
    return [dict(n=n, square=str(rectangle(n, n, q)), wider=str(rectangle(n, n+1, q)))
            for n in (1, 2, 4, 8)]


if __name__ == "__main__":
    print(json.dumps({"undamped": samples(Fraction(1)),
                      "damped": samples(Fraction(1, 2))}, sort_keys=True))
