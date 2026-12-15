"""Test whether a linear conservation argument transfers to an affine update."""

from itertools import product
import json


def update(x, y):
    return x + y, 1 - x - y


if __name__ == "__main__":
    cells = list(product(range(2), repeat=2))
    print(json.dumps({"basis_passes": all(sum(update(*v)) == 1 for v in cells if sum(v) == 1),
                      "violations": [v for v in cells if sum(update(*v)) != sum(v)]}))
