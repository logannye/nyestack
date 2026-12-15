"""Integrate squared values and weak derivatives of continuous piecewise affine spikes."""

from fractions import Fraction
import json


def integrals(nodes):
    mass = energy = Fraction()
    for (x, u), (y, v) in zip(nodes, nodes[1:]):
        length = Fraction(y) - x
        if length <= 0:
            raise ValueError("Breakpoints must increase strictly")
        mass += length * (u*u + u*v + v*v) / 3
        energy += (u-v)**2 / length
    return mass, energy


def spike(m, height):
    radius = Fraction(1, m*m)
    profile = [(-1, 0), (-radius, 0), (0, height), (radius, 0), (1, 0)]
    mass, energy = integrals(profile)
    return dict(m=m, height=str(height), mass=str(mass), energy=str(energy))


if __name__ == "__main__":
    print(json.dumps({case: [spike(m, Fraction(1, m**power)) for m in (2, 4, 8)]
                      for case, power in (("critical", 1), ("smaller", 2))}, sort_keys=True))
