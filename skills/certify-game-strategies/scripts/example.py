"""Join two response branches at their information sets and check all deterministic policies."""

from itertools import product
import json


def assess(observations, responses):
    for label, row in (("observations", observations), ("responses", responses)):
        if len(row) != 2 or any(type(x) is not int or x not in (0, 1) for x in row):
            raise ValueError(f"{label}: supply one binary entry for each opponent bit 0 and 1")
    choices = {}
    conflicts = []
    losses = []
    for bit, (signal, guess) in enumerate(zip(observations, responses, strict=True)):
        if choices.setdefault(signal, guess) != guess:
            conflicts.append(signal)
        if guess != bit:
            losses.append(bit)
    return dict(responses=responses, conflicts=conflicts, losses=losses,
                forced=not conflicts and not losses)


def game(visible):
    signals = (0, 1) if visible else (0, 0)
    return [assess(signals, moves) for moves in product((0, 1), repeat=2)]


if __name__ == "__main__":
    print(json.dumps({"visible": game(True), "hidden": game(False)}, sort_keys=True))
