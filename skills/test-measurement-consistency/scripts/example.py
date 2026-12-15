"""Check a scalar contrast for two estimates with a rational joint covariance."""

from fractions import Fraction
import json


def contrast(first, second, var_a, var_b, covariance):
    a, b, va, vb, c = map(Fraction, (first, second, var_a, var_b, covariance))
    if va < 0 or vb < 0 or c*c > va*vb:
        raise ValueError("Reconstruct a positive semidefinite two-estimate covariance")
    d = a - b
    variance = va + vb - 2*c
    return dict(difference=d, variance=variance, deterministic_conflict=variance == 0 and d != 0,
                squared_standardized=d*d / variance if variance else None)


if __name__ == "__main__":
    print(json.dumps({"shared": contrast(2, 1, 1, 1, "9/10"),
                      "independent": contrast(2, 1, 1, 1, 0)}, default=str, sort_keys=True))
