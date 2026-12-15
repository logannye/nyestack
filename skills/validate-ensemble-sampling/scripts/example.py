"""Combine exact sector means only with complete support for the specified mixture."""

from fractions import Fraction
import json


def mixture(weights, means):
    """Treat means as known within each sector, independently of the mixture weights."""
    if not means.keys() <= weights.keys():
        raise ValueError("Every supplied sector needs a target weight")
    mass = {key: Fraction(value) for key, value in weights.items()}
    total = sum(mass.values())
    if total <= 0 or min(mass.values()) < 0:
        raise ValueError("Use nonnegative sector weights with positive total mass")
    covered = sum((mass[key] for key in means), Fraction())
    numerator = sum((mass[key] * Fraction(value) for key, value in means.items()), Fraction())
    return dict(coverage=covered / total, conditional=numerator / covered if covered else None,
                equilibrium=numerator / total if covered == total else None)


if __name__ == "__main__":
    sectors = {"up": 1, "down": 1}
    print(json.dumps({"energy": mixture(sectors, {"up": 3, "down": 3}),
                      "trapped_energy": mixture(sectors, {"up": 3}),
                      "magnetization": mixture(sectors, {"up": 1, "down": -1}),
                      "trapped_magnetization": mixture(sectors, {"up": 1})},
                     default=str, sort_keys=True))
