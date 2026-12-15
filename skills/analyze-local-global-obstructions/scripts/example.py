"""Find roots of a product and of its factors in small residue rings."""

import json
from math import isqrt, prod


def roots(radicands, modulus):
    return [x for x in range(modulus)
            if prod(x * x - a for a in radicands) % modulus == 0]


def nonnegative_integer_roots(radicands):
    return sorted({isqrt(a) for a in radicands if a >= 0 and isqrt(a)**2 == a})


if __name__ == "__main__":
    values = (13, 17, 221)
    print(json.dumps({
        "radicands": values,
        "modulus": 15,
        "factor_roots": [roots([a], 15) for a in values],
        "product_roots": roots(values, 15),
        "moduli": [1, 120],
        "missing": [m for m in range(1, 121) if not roots(values, m)],
        "integer_roots": nonnegative_integer_roots(values),
        "control_roots": nonnegative_integer_roots((*values, 25)),
    }, sort_keys=True))
