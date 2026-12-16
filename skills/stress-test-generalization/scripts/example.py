"""Reweight fixed empirical site rates and bound missing binary outcomes."""

from fractions import Fraction
import json


def evaluate(rows=((90, 18, 9), (10, 1, 4))):
    """Reweight two sites with distinct paired error contrasts."""
    if len(rows) != 2 or any(len(row) != 3 or any(type(x) is not int for x in row)
                            or row[0] <= 0 or not 0 <= min(row[1:]) <= max(row[1:]) <= row[0] for row in rows):
        raise ValueError("Supply sample size and two valid error counts at each of two sites")
    a, b = (Fraction(new - old, n) for n, old, new in rows)
    observed_mix = Fraction(rows[1][0], sum(n for n, _, _ in rows))
    if a == b:
        raise ValueError("Identical site contrasts have no unique tie point")
    crossing = -a / (b - a)
    observed = a + observed_mix * (b - a)
    unknown = Fraction(1, 10)
    known = (1 - unknown) * observed
    return dict(observed_excess=str(observed), tie_at_B=str(crossing),
                balanced_excess=str((a + b) / 2),
                with_unseen_site=[str(known - unknown), str(known + unknown)])


if __name__ == "__main__":
    print(json.dumps(evaluate(), sort_keys=True))
