"""Exact probability loss for a restriction of a finite preimage game."""

from fractions import Fraction
import json


def analyze(table, answers):
    """Sample a uniform table index. An absent answer means abstention."""
    if not table or any(type(y) is not int for y in table):
        raise ValueError("use a nonempty table of integer labels")
    even = [y for y in table if y % 2 == 0]
    if not even:
        raise ValueError("an even challenge must have positive probability")

    def wins(y):
        index = answers.get(y)
        return type(index) is int and 0 <= index < len(table) and table[index] == y

    def probability(labels):
        return Fraction(sum(wins(y) for y in labels), len(labels))

    taken = Fraction(len(even), len(table))
    reduced = Fraction(sum(y % 2 == 0 and wins(y) for y in table), len(table))
    return dict(conditional=str(probability(even)), uniform_labels=str(probability(set(even))),
                call_probability=str(taken), reduced=str(reduced),
                unrestricted=str(probability(table)), failures=sorted(set(y for y in table if not wins(y))))


if __name__ == "__main__":
    outputs = (0, 0, 0, 0, 1, 2, 2, 3)
    print(json.dumps(dict(constant=analyze(outputs, {0: 1, 2: 1}),
                          rare_failure=analyze(outputs, {0: 3, 1: 4, 2: 6})), sort_keys=True))
