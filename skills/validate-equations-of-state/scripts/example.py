"""Check thermodynamic derivatives of two polynomial interpolants exactly."""

from fractions import Fraction
import json


def audit(temperature, volume, drift=0):
    t, v, delta = map(Fraction, (temperature, volume, drift))
    if min(t, v) <= 0:
        raise ValueError("Use positive temperature and specific volume")
    h = min(t, v) / 2

    def potential(x, y):
        return (y-1)**2 - (x-1)*(y-1) - x*x/2

    def pressure(x, y):
        return 2*(1-y) + x-1 + delta*(x-1)*(x-2)

    def entropy(x, y):
        return x + y-1

    def dt(f):
        return (f(t+h, v) - f(t-h, v)) / (2*h)

    def dv(f):
        return (f(t, v+h) - f(t, v-h)) / (2*h)

    p = pressure(t, v)
    return dict(pressure=p, pressure_error=p + dv(potential),
                entropy_error=entropy(t, v) + dt(potential),
                maxwell_error=dt(pressure) - dv(entropy),
                heat_capacity=t*dt(entropy), pressure_volume_slope=dv(pressure))


if __name__ == "__main__":
    print(json.dumps({case: [audit(t, 1, drift) for t in (1, "3/2", 2)]
                      for case, drift in (("consistent", 0), ("drift", 1))},
                     default=str, sort_keys=True))
