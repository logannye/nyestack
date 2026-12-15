"""Subspace energies, block bounds and a discarded Schmidt tail."""

from fractions import Fraction
import json


def exact(x):
    if type(x) not in (int, Fraction):
        raise ValueError("supply integer or Fraction data")
    return Fraction(x)


def diagonal(energies, kept):
    energies = [exact(x) for x in energies]
    if (len(kept) < 2 or any(type(i) is not int or not 0 <= i < len(energies) for i in kept)
            or len(set(kept)) != len(kept)):
        raise ValueError("retain at least two distinct basis indices in range")
    ritz = sorted(energies[i] for i in kept)[:2]
    full = sorted(energies)[:2]
    return dict(ritz=list(map(str, ritz)), full=list(map(str, full)),
                ritz_gap=str(ritz[1]-ritz[0]), full_gap=str(full[1]-full[0]))


def enclosure(retained_min, discarded_floor, coupling_bound):
    e, d, b = map(exact, (retained_min, discarded_floor, coupling_bound))
    if d <= e or b < 0:
        raise ValueError("require discarded floor above retained minimum and nonnegative norm bound")
    return [str(e - b*b/(d-e)), str(e)]


def schmidt(a, b):
    """State a|00> + b|11> truncated to |00>, observable X tensor X."""
    a, b = map(exact, (a, b))
    if a < b or b < 0 or a*a + b*b != 1:
        raise ValueError("supply ordered nonnegative normalized amplitudes")
    return dict(discarded_weight=str(b*b), observable_error=str(2*a*b),
                norm_bound=str(2*b))


def example():
    energies = [0, 1, 4, 7]
    return dict(missing=diagonal(energies, [0, 2]), retained=diagonal(energies, [0, 1]),
                coupled=enclosure(0, 4, 1), tail=schmidt(Fraction(4, 5), Fraction(3, 5)))


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
