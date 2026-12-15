"""Uniform half-transmission layers and passive rotations of Stokes coordinates."""

from fractions import Fraction
import json


def stokes(beam):
    i, q, u, v = map(Fraction, beam)
    if i < 0 or q*q + u*u + v*v > i*i:
        raise ValueError("Supply nonnegative intensity covering the polarization magnitude")
    return i, q, u, v


def rotate(beam, cosine, sine):
    """Supply cosine and sine of twice the angle of the new reference axis."""
    i, q, u, v = stokes(beam)
    c, s = map(Fraction, (cosine, sine))
    if c*c + s*s != 1:
        raise ValueError("The double-angle basis coefficients must lie on the unit circle")
    return i, c*q + s*u, c*u - s*q, v


def slab(beam, layers, source=0):
    i, q, u, v = stokes(beam)
    source = Fraction(source)
    if type(layers) is not int or not 0 <= layers <= 1024 or source < 0:
        raise ValueError("Use 0 to 1024 whole layers and nonnegative source intensity")
    transmission = Fraction(1, 2**layers)
    return (transmission*i + (1-transmission)*source,
            transmission*q, transmission*u, transmission*v)


if __name__ == "__main__":
    incident = (10, 6, 2, 1)
    rotated = rotate(incident, "3/5", "4/5")
    print(json.dumps({"vacuum": slab(incident, 0), "absorption": slab(incident, 1),
                      "restored": rotate(slab(rotated, 1), "3/5", "-4/5")},
                     default=str, sort_keys=True))
