"""Replay small equality-form real SDPs over rationals. No solver or tolerance."""

from fractions import Fraction
import json


def rational(value):
    if type(value) not in (int, str, Fraction):
        raise ValueError("Use an integer, rational string or Fraction, never a rounded float")
    return Fraction(value)


def vector(values, n):
    if not isinstance(values, (tuple, list)) or len(values) != n:
        raise ValueError(f"Expected {n} scalar entries. Restore the original variable order.")
    return tuple(map(rational, values))


def matrix(rows, n):
    if n < 1 or not isinstance(rows, (tuple, list)) or len(rows) != n:
        raise ValueError(f"Supply {n} rows of a nonempty square matrix.")
    a = tuple(vector(row, n) for row in rows)
    if a != tuple(zip(*a)):
        raise ValueError("Expected symmetric entries. Check the off-diagonal convention.")
    return a


def psd(rows):
    """Exact elimination by congruence, retaining singular faces."""
    a = matrix(rows, len(rows))
    while a:
        pivot, *u = a[0]
        if pivot < 0 or (pivot == 0 and any(u)):
            return False
        a = tuple(tuple(x - (v * w / pivot if pivot else 0)
                        for x, w in zip(row[1:], u)) for row, v in zip(a[1:], u))
    return True


def inner(a, x):
    return sum(v * w for r, s in zip(a, x) for v, w in zip(r, s))


def certify(c, operators, rhs, *, x=None, y=None):
    """Maximize <C,X> subject to <A_i,X>=b_i, X PSD. Rebuild dual slack."""
    n = len(c)
    c = matrix(c, n)
    a = tuple(matrix(op, n) for op in operators)
    b = vector(rhs, len(a))
    if x is None and y is None:
        raise ValueError("Supply a primal X or dual multipliers y.")
    lower = upper = None
    if x is not None:
        x = matrix(x, n)
        if not psd(x):
            raise ValueError("Primal X is not PSD. Reconstruct a feasible witness.")
        for i, op in enumerate(a):
            if inner(op, x) != b[i]:
                raise ValueError(f"Equality {i} failed. Check units and trace coefficients.")
        lower = inner(c, x)
    if y is not None:
        y = vector(y, len(a))
        slack = [[sum(t * op[i][j] for t, op in zip(y, a)) - c[i][j]
                  for j in range(n)] for i in range(n)]
        if not psd(slack):
            raise ValueError("Dual slack is not PSD. Repair y or withdraw the upper bound.")
        upper = sum(t * v for t, v in zip(y, b))
    return {"lower": lower, "upper": upper, "optimal": lower is not None and lower == upper}


def example():
    identity = [[1, 0], [0, 1]]
    c = [[0, 0], [0, 1]]
    exact = certify(c, [identity], [1], x=c, y=[1])
    try:
        certify(c, [identity], [1], y=["999999999999/1000000000000"])
    except ValueError as error:
        return {"optimum": exact, "rejected": str(error), "singular": psd([[1, 0], [0, 0]])}
    raise AssertionError("A negative diagonal cannot certify the dual upper bound")


if __name__ == "__main__":
    print(json.dumps(example(), default=str, sort_keys=True))
