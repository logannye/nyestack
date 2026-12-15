"""Check explicit hitting sets for low-degree univariate polynomials over F5."""

from itertools import product
import json


def hitting_set(degree):
    if type(degree) is not int or not 0 <= degree < 5:
        raise ValueError("the degree must be in 0..4 for this F5 construction")
    return range(degree + 1)


def evaluate(coefficients, point):
    terms = reversed(coefficients)
    value = next(terms, 0) % 5
    for coefficient in terms:
        value = (value * point + coefficient) % 5
    return value


def audit(degree, points):
    if type(degree) is not int or not 0 <= degree <= 5:
        raise ValueError("finite audit supports degrees 0..5")
    points = list(points)
    if any(type(x) is not int or not 0 <= x < 5 for x in points):
        raise ValueError("use residues in 0..4")
    tested = 0
    first_miss = None
    misses = 0
    for coefficients in product(range(5), repeat=degree + 1):
        if not any(coefficients):
            continue
        tested += 1
        if not any(evaluate(coefficients, x) for x in points):
            misses += 1
            if first_miss is None:
                first_miss = coefficients
    return dict(tested=tested, points=points, misses=misses, first_miss=first_miss)


def example():
    points = hitting_set(2)
    return dict(full=audit(2, points), short=audit(2, points[:-1]),
                higher_degree=audit(5, range(5)))


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
