"""Local anomaly coefficients for integer charges under up to three U(1) factors."""

from itertools import combinations_with_replacement
import json


def coefficients(species):
    """Each species is (chirality, positive multiplicity, charge vector)."""
    if not species:
        raise ValueError("state the matter content explicitly")
    width = len(species[0][2])
    if not 1 <= width <= 3:
        raise ValueError("use one to three U(1) factors")
    rows = []
    for chirality, multiplicity, charges in species:
        if (chirality not in ("L", "R") or type(multiplicity) is not int or multiplicity < 1
                or len(charges) != width or any(type(x) is not int for x in charges)):
            raise ValueError("use L or R, a positive integer count and a common integer charge basis")
        rows.append((multiplicity if chirality == "L" else -multiplicity, charges))
    linear = [sum(n*q[i] for n, q in rows) for i in range(width)]
    cubic = {f"{i}{j}{k}": sum(n*q[i]*q[j]*q[k] for n, q in rows)
             for i, j, k in combinations_with_replacement(range(width), 3)}
    return dict(linear=linear, cubic=cubic, local_cancellation=not any(linear + list(cubic.values())))


def example():
    return dict(chiral=coefficients([("L", 2, [1]), ("L", 1, [-2])]),
                paired=coefficients([("L", 1, [1]), ("L", 1, [-1])]),
                mixed=coefficients([("L", 1, [1, 2]), ("L", 1, [-1, 2]), ("L", 2, [0, -2])]))


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
