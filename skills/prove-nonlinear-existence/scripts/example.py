"""Replay rational contraction bounds for a diagonal equation on bounded sequences."""

from fractions import Fraction
import json


def check(cutoff, delta, radius):
    if type(cutoff) is not int or cutoff < 1:
        raise ValueError("Use a positive integer cutoff")
    if any(type(x) not in (int, Fraction) for x in (delta, radius)) or radius <= 0:
        raise ValueError("Supply exact rationals and a positive radius")
    center = Fraction(1, 4)
    projected = abs(center + center**2 - Fraction(5, 16))
    result = dict(cutoff=cutoff, delta=str(delta), radius=str(radius),
                  projected_residual=str(projected))
    if delta == 0:
        return dict(result, status="singular tail")
    inverse = Fraction(1, abs(delta))
    defect = max(projected, inverse / (cutoff + 1)**2)
    q = max(2 * (center + radius), 2 * radius * inverse)
    image = defect + q * radius
    passed = q < 1 and image <= radius
    return dict(result, defect=str(defect), lipschitz=str(q), image_radius=str(image),
                status="contraction" if passed else "inconclusive")


if __name__ == "__main__":
    r = Fraction(1, 8)
    print(json.dumps(dict(closed=check(7, 1, r), coarse=check(3, 1, r),
                          omitted=check(7, 0, r)), sort_keys=True))
