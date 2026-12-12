"""Exact conditional coverage for independent draws of colored symbols."""

from collections import Counter
from fractions import Fraction
import json


TARGET = ("AB", "CD")
SAMPLERS = {
    "faithful": TARGET,
    "collapsed": ("A", "C"),
    "swapped": ("CD", "AB"),
    "skewed": ("AAAB", "CCCD"),
}


def marginal(draws):
    mass = Counter()
    for symbols in draws:
        for symbol in symbols:
            mass[symbol] += Fraction(1, len(draws) * len(symbols))
    return mass


def evaluate(draws):
    actual, target = marginal(draws), marginal(TARGET)
    distance = sum(abs(actual[s] - target[s]) for s in actual.keys() | target.keys()) / 2
    valid = Fraction()
    coverage = {1: Fraction(), 4: Fraction()}
    for symbols, modes in zip(draws, TARGET, strict=True):
        for mode in modes:
            chance = Fraction(symbols.count(mode), len(symbols))
            valid += chance / len(TARGET)
            for n in coverage:
                seen = 1 - (1 - chance) ** n
                coverage[n] += seen / (len(TARGET) * len(modes))
    return {
        "pooled_tv": str(distance),
        "valid": str(valid),
        "expected_coverage": {n: str(value) for n, value in coverage.items()},
    }


if __name__ == "__main__":
    print(json.dumps({name: evaluate(draws) for name, draws in SAMPLERS.items()}, sort_keys=True))
