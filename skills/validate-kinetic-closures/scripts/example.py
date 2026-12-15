"""Check a finite moment obstruction and the support of a restricted identity."""

from fractions import Fraction
import json


def moments(velocities):
    values = tuple(velocities)
    if not values or any(type(v) is not int for v in values):
        raise ValueError("Supply a nonempty list of integer particle velocities")
    return tuple(sum(v**j for v in values) for j in range(4))


def compare(left, right):
    m, n = moments(left), moments(right)
    if m[:3] != n[:3]:
        raise ValueError("Match mass, momentum and second moment before comparing flux")
    gap = abs(m[3] - n[3])
    return dict(measured=m[:3], flux=(m[3], n[3]), separates=gap > 0,
                worst_case_error_at_least=str(Fraction(gap, 2)))


def restricted(velocities, speed=2):
    values = tuple(velocities)
    mass, momentum, _, flux = moments(values)
    if type(speed) is not int or speed <= 0 or any(abs(v) != speed for v in values):
        raise ValueError("Check each particle against the specified two-velocity support")
    return dict(mass=mass, momentum=momentum, flux=flux, prediction=speed**2 * momentum)


if __name__ == "__main__":
    pair = compare([-2] * 5 + [2] * 5, [-1] * 8 + [4] * 2)
    print(json.dumps(dict(obstruction=pair, restricted=restricted([-2, 2, 2, 2])),
                     sort_keys=True))
