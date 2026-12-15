"""Compare a matched geometric expansion with a rational amplitude at a second point."""

from fractions import Fraction
import json


def compare(order, anchor, probe, *, drift=0, schemes=("A", "A")):
    if type(order) is not int or order < 0:
        raise ValueError("Use a nonnegative integer order")
    if any(type(x) not in (int, Fraction) for x in (anchor, probe, drift)):
        raise ValueError("Use exact rational inputs")
    if not isinstance(schemes, tuple) or len(schemes) != 2 or not all(
            isinstance(s, str) and s.strip() for s in schemes):
        raise ValueError("Supply the two scheme names")
    if schemes[0] != schemes[1]:
        return dict(status="convert schemes")
    if not (0 <= anchor < 1 and 0 <= probe < 1):
        return dict(status="outside overlap")
    if anchor == probe:
        return dict(status="fit only")
    a, b = Fraction(anchor), Fraction(probe)

    def full(x):
        return 1 / (1 + x)

    def series(x):
        return sum((-x)**j for j in range(order + 1))

    offset = full(a) - series(a)

    def prediction(x):
        return series(x) + offset + drift * (x - a)

    bound = sum(x**(order+1) / (1+x) for x in (a, b))
    error = abs(full(b) - prediction(b))
    return dict(fit_error=str(abs(full(a) - prediction(a))), constant=str(1 + offset),
                probe_error=str(error), bound=str(bound),
                status="within bound" if error <= bound else "violated")


if __name__ == "__main__":
    points = 1, Fraction(1, 8), Fraction(1, 4)
    print(json.dumps(dict(matched=compare(*points), wrong_slope=compare(*points, drift=1),
                          unconverted=compare(*points, schemes=("A", "B"))), sort_keys=True))
