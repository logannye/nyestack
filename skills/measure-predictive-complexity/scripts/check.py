"""Partition positive-mass histories by their exact future word laws."""

from collections import Counter, defaultdict
from itertools import product

from science import array, fields, integer, rational


PATH_LIMIT = 1024


def distribution(row, path, n):
    values = [rational(x, f"{path}[{i}]") for i, x in enumerate(array(row, path, n, n))]
    if min(values) < 0 or sum(values) != 1:
        raise ValueError(f"{path}: supply nonnegative probabilities summing to one")
    return values


def partition(initial, transition, symbols, history, horizon):
    joint = defaultdict(Counter)
    for states in product(range(len(initial)), repeat=history + horizon):
        mass = initial[states[0]]
        for i, j in zip(states, states[1:]):
            mass *= transition[i][j]
        if mass:
            word = tuple(symbols[i] for i in states)
            joint[word[:history]][word[history:]] += mass

    classes = defaultdict(list)
    for prefix, row in sorted(joint.items()):
        total = sum(row.values())
        law = tuple((word, mass / total) for word, mass in sorted(row.items()))
        classes[law].append((prefix, total))
    return classes


def separate(classes):
    if len(classes) == 1:
        return None
    left, right = list(classes)[:2]
    a, b = dict(left), dict(right)
    word = next(w for w in sorted(a.keys() | b.keys()) if a.get(w, 0) != b.get(w, 0))
    return dict(histories=[list(classes[law][0][0]) for law in (left, right)],
                continuation=list(word), probabilities=[str(row.get(word, 0)) for row in (a, b)])


def check(problem, evidence):
    s = fields(problem["system"], "system", "version", "kind", "initial", "transition",
               "symbols", "history", "horizon")
    integer(s["version"], "system.version", 1, 1)
    if s["kind"] != "source":
        raise ValueError("system.kind: use source for deterministic emissions from a finite chain")
    n = len(array(s["initial"], "system.initial", 1, 4))
    initial = distribution(s["initial"], "system.initial", n)
    transition = [distribution(row, f"system.transition[{i}]", n)
                  for i, row in enumerate(array(s["transition"], "system.transition", n, n))]
    symbols = array(s["symbols"], "system.symbols", n, n)
    for i, symbol in enumerate(symbols):
        integer(symbol, f"system.symbols[{i}]", 0, 255)
    history = integer(s["history"], "system.history", 1, 8)
    horizon = integer(s["horizon"], "system.horizon", 1, 8)
    count = fields(problem["claim"], "claim", "classes")["classes"]
    if type(count) is not int or count < 1:
        raise ValueError("claim.classes: state the proposed number of classes as a positive integer")
    if fields(evidence, "evidence", "recompute")["recompute"] is not True:
        raise ValueError("evidence.recompute: set true to recompute the partition from the source")

    paths = n ** (history + horizon)
    if paths > PATH_LIMIT:
        return "unresolved", dict(paths=paths, limit=PATH_LIMIT,
                                  reason="Too many hidden paths. A shorter window changes the claim.")
    classes = partition(initial, transition, symbols, history, horizon)
    groups = [dict(histories=[list(h) for h, _ in members],
                   history_probabilities=[str(p) for _, p in members],
                   forecast=[dict(word=list(w), probability=str(p)) for w, p in law])
              for law, members in classes.items()]
    status = "verified" if count == len(classes) else "refuted"
    return status, dict(classes=len(classes), groups=groups, witness=separate(classes), paths=paths)
