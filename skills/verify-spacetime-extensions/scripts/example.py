"""Check an overlap identity and the direction of conditional regularity claims."""

from fractions import Fraction
import json


def chart(kappa, shift):
    if any(type(x) not in (int, Fraction) for x in (kappa, shift)) or kappa <= 0:
        raise ValueError("Supply exact rational coefficients with positive kappa")
    cross = kappa * shift
    pole = Fraction(1, kappa) - kappa * shift**2
    determinant = -kappa * pole - cross**2
    return dict(cross=str(cross), pole=str(pole), determinant=str(determinant),
                smooth_across_zero=pole == 0 and determinant < 0)


def implies(known, target, *, exists):
    """Assume nested finite C^k extension classes with all other conditions fixed."""
    if any(type(k) is not int or k < 0 for k in (known, target)) or type(exists) is not bool:
        raise ValueError("Give nonnegative integer regularities and a Boolean existence premise")
    return known >= target if exists else known <= target


if __name__ == "__main__":
    print(json.dumps(dict(extended=chart(2, Fraction(1, 2)), original=chart(2, 0),
                          no_c2_excludes_c0=implies(2, 0, exists=False),
                          no_c2_excludes_c2=implies(2, 2, exists=False)), sort_keys=True))
