"""Finite real Choi matrices for complex qubit channels, input index first."""

from fractions import Fraction
from itertools import combinations, product
import json


def matrix(rows, size):
    if len(rows) != size or any(len(row) != size for row in rows):
        raise ValueError(f"expected a {size} by {size} matrix")
    if any(type(x) not in (int, Fraction) for row in rows for x in row):
        raise ValueError("supply real integer or Fraction entries")
    return tuple(tuple(map(Fraction, row)) for row in rows)


def determinant(rows):
    if not rows:
        return Fraction(1)
    return sum((-1)**k * x * determinant([r[:k] + r[k+1:] for r in rows[1:]])
               for k, x in enumerate(rows[0]))


def choi_from_kraus(operators):
    ops = [matrix(op, 2) for op in operators]
    if not ops:
        raise ValueError("supply at least one Kraus operator")
    indices = tuple(product(range(2), repeat=2))
    return tuple(tuple(sum(op[a][i] * op[b][j] for op in ops) for j, b in indices)
                 for i, a in indices)


def transpose_choi():
    # The image of |i><j| is |j><i|.
    return tuple(tuple(int(a == j and b == i) for j, b in product(range(2), repeat=2))
                 for i, a in product(range(2), repeat=2))


def dephasing(coherence):
    return matrix(((1, 0, 0, coherence), (0, 0, 0, 0),
                   (0, 0, 0, 0), (coherence, 0, 0, 1)), 4)


def check(choi):
    j = matrix(choi, 4)
    if j != tuple(zip(*j)):
        raise ValueError("expected a real symmetric Choi matrix")
    trace = [[sum(j[2*i+a][2*k+a] for a in range(2)) for k in range(2)] for i in range(2)]
    tp = trace == [[1, 0], [0, 1]]
    negative = None
    for order in range(1, 5):
        for ids in combinations(range(4), order):
            minor = determinant([[j[r][s] for s in ids] for r in ids])
            if minor < 0:
                negative = dict(indices=list(ids), value=str(minor))
                break
        if negative:
            break
    a, b = 1 - trace[0][0], 1 - trace[1][1]
    dominated = a >= 0 and b >= 0 and a*b >= trace[0][1]**2
    return dict(cp=negative is None, tp=tp, channel=tp and negative is None,
                branch=negative is None and dominated,
                output_trace=[list(map(str, row)) for row in trace], negative_minor=negative)


def example():
    x = ((0, 1), (1, 0))
    project = ((1, 0), (0, 0))
    return dict(transpose=check(transpose_choi()), bit_flip=check(choi_from_kraus([x])),
                postselection=check(choi_from_kraus([project])))


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
