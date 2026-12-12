"""Compare completion under showing and hiding a hint in two exact populations."""

from fractions import Fraction
import json


def compare(novices):
    # Each group gives (completions, eligible) with the hint hidden, then shown.
    groups = {"novice": novices, "expert": ((48, 60), (18, 20))}
    hidden, shown = zip(*groups.values())
    y0, n0 = map(sum, zip(*hidden))
    y1, n1 = map(sum, zip(*shown))
    total = n0 + n1
    low = high = Fraction(0)
    missing = []
    for group, ((done0, size0), (done1, size1)) in groups.items():
        mass = Fraction(size0 + size1, total)
        for arm, done, size, sign in (("hidden", done0, size0, -1), ("shown", done1, size1, 1)):
            if size:
                change = sign * mass * Fraction(done, size)
                low += change
                high += change
            else:
                missing.append([group, arm])
                low += mass * min(0, sign)
                high += mass * max(0, sign)

    return {
        "groups": groups,
        "observed_difference": Fraction(y1, n1) - Fraction(y0, n0),
        "missing": missing,
        "effect_given_exchangeability": [low, high],
        "effect_given_consistency_only": [
            Fraction(y1 - (y0 + n1), total),
            Fraction(y1 + n0 - y0, total),
        ],
    }


if __name__ == "__main__":
    print(json.dumps({
        "overlap": compare(((2, 10), (12, 30))),
        "mandatory_for_novices": compare(((0, 0), (16, 40))),
    }, default=str, sort_keys=True))
