"""Evaluate routing after inspection under a known two-step logging policy."""

from fractions import Fraction
import json


DIRECT = Fraction(11, 20)
COST = Fraction(1, 10)
INSPECTION_PROBABILITY = Fraction(1, 2)
# History, action, joint probability under the logger, conditional action probability, mean reward.
INSPECTED = (
    ("clear", "approve", Fraction(1, 8), Fraction(1, 3), Fraction(4, 5)),
    ("clear", "review", Fraction(1, 4), Fraction(2, 3), Fraction(1, 2)),
    ("flag", "review", Fraction(1, 8), Fraction(1), Fraction(2, 5)),
)


def evaluate(policy):
    coverage = terminal = Fraction(0)
    weights = {}
    for history, action, mass, probability, reward in INSPECTED:
        if policy[history] == action:
            weight = 1 / (INSPECTION_PROBABILITY * probability)
            weights[history] = weight
            coverage += mass * weight
            terminal += mass * weight * reward

    missing = sorted(policy.keys() - weights.keys())
    # The exact law covers every history before the final action. Its reward lies in [0, 1].
    low = terminal - COST
    high = low + (1 - coverage)
    return {
        "weights": weights,
        "unsupported": [[history, policy[history]] for history in missing],
        "unsupported_mass": 1 - coverage,
        "renormalized_value": terminal / coverage - COST if coverage else None,
        "value_bounds": [low, high],
        "beats_direct_guaranteed": low > DIRECT,
    }


if __name__ == "__main__":
    print(json.dumps({
        "direct": DIRECT,
        "approve_all": evaluate({"clear": "approve", "flag": "approve"}),
        "review_flags": evaluate({"clear": "approve", "flag": "review"}),
        "review_all": evaluate({"clear": "review", "flag": "review"}),
    }, default=str, sort_keys=True))
