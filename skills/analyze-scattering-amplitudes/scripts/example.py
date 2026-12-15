"""Test a complex momentum candidate in a one-channel rational amplitude."""

from fractions import Fraction
import json


def pole(a, b, real, imag):
    if any(type(x) not in (int, Fraction) for x in (a, b, real, imag)):
        raise ValueError("Use integer or rational coefficients and momentum components")
    u, v = real, imag
    denominator = a - b * (u*u - v*v) + v, -2*b*u*v - u
    if any(denominator):
        return dict(status="regular", denominator=list(map(str, denominator)))
    dr, di = -2*b*u, -2*b*v - 1
    norm = dr*dr + di*di
    if norm == 0:
        return dict(status="multiple pole")
    residue = Fraction(dr, norm), Fraction(-di, norm)
    sheet = "continued" if v < 0 else "physical" if v > 0 else "real axis"
    return dict(status="simple pole", sheet=sheet, residue_k=list(map(str, residue)))


def cusp(a, radius):
    """For b = 0 and a > 0, evaluate below, at and above threshold."""
    if any(type(x) not in (int, Fraction) or x <= 0 for x in (a, radius)):
        raise ValueError("Use positive rational a and search radius")
    intensity = [Fraction(1, (a+radius)**2), Fraction(1, a*a),
                 Fraction(1, a*a + radius**2)]
    return dict(intensity=list(map(str, intensity)), pole_inside_closed_disk=a <= radius,
                pole_imaginary_part=str(-a))


if __name__ == "__main__":
    half = Fraction(1, 2)
    print(json.dumps(dict(cusp=cusp(1, half), resonance=pole(Fraction(5, 4), 1, 1, -half),
                          wrong_sheet=pole(Fraction(5, 4), 1, 1, half)), sort_keys=True))
