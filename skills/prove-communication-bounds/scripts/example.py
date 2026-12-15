"""Test candidate leaves for equality when the transcript determines the output."""

from itertools import product
import json


def inspect_leaf(cells):
    pairs = set(cells)
    if not pairs:
        raise ValueError("provide a reachable leaf with at least one input pair")
    rows = {x for x, _ in pairs}
    columns = {y for _, y in pairs}
    missing = next((p for p in product(sorted(rows), sorted(columns)) if p not in pairs), None)
    values = {int(x == y) for x, y in pairs}
    return dict(monochromatic=len(values) == 1, missing=missing,
                valid=missing is None and len(values) == 1)


def example():
    domain = range(4)
    diagonal = [(i, i) for i in domain]
    transcripts = {}
    for x, y in product(domain, repeat=2):
        transcript = f"{x:02b}{int(x == y)}"
        transcripts.setdefault(transcript, []).append((x, y))
    return dict(diagonal=inspect_leaf(diagonal),
                singletons=[inspect_leaf([p]) for p in diagonal],
                leaves={t: dict(cells=pairs, **inspect_leaf(pairs))
                        for t, pairs in transcripts.items()})


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))
