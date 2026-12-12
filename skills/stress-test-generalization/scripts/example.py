"""Reweight fixed empirical site rates and bound missing binary outcomes."""

from fractions import Fraction
import json


def evaluate():
    rows = [(90, 18, 9), (10, 1, 4)]
    a, b = (Fraction(new - old, n) for n, old, new in rows)
    observed_mix = Fraction(rows[1][0], sum(n for n, _, _ in rows))
    crossing = -a / (b - a)
    observed = a + observed_mix * (b - a)
    unknown = Fraction(1, 10)
    known = (1 - unknown) * observed
    return dict(observed_excess=str(observed), tie_at_B=str(crossing),
                balanced_excess=str((a + b) / 2),
                with_unseen_site=[str(known - unknown), str(known + unknown)])


if __name__ == "__main__":
    print(json.dumps(evaluate(), sort_keys=True))
