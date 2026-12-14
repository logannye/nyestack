"""Check stationary ordered pairs before and after a deterministic observation."""

from fractions import Fraction
from math import lcm

from science import array, fields, integer, rational


def distribution(row, path, n):
    values = [rational(x, f"{path}[{i}]") for i, x in enumerate(array(row, path, n, n))]
    if any(x < 0 for x in values) or sum(values) != 1:
        raise ValueError(f"{path}: use nonnegative probabilities summing exactly to one")
    return values


def describe(pairs):
    n = len(pairs)
    currents = [[pairs[i][j] - pairs[j][i] for j in range(n)] for i in range(n)]
    witness = next((dict(edge=[i, j], forward=str(pairs[i][j]), reverse=str(pairs[j][i]),
                         net=str(currents[i][j])) for i in range(n) for j in range(i + 1, n)
                    if currents[i][j]), None)
    return dict(pairs=[list(map(str, row)) for row in pairs],
                currents=[list(map(str, row)) for row in currents], witness=witness)


def check(problem, evidence):
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to reconstruct ordered pairs")
    s = fields(problem["system"], "system", "version", "kind", "initial", "transition", "symbols")
    integer(s["version"], "system.version", 1, 1)
    if s["kind"] != "currents":
        raise ValueError("system.kind: use currents with ordinary reversal of consecutive states")
    n = len(array(s["initial"], "system.initial", 1, 64))
    pi = distribution(s["initial"], "system.initial", n)
    rows = [distribution(row, f"system.transition[{i}]", n)
            for i, row in enumerate(array(s["transition"], "system.transition", n, n))]
    labels = [integer(x, f"system.symbols[{i}]", 0, n - 1)
              for i, x in enumerate(array(s["symbols"], "system.symbols", n, n))]
    if set(labels) != set(range(max(labels) + 1)):
        raise ValueError("system.symbols: number observed labels consecutively from zero")
    claim = fields(problem["claim"], "claim", "balanced", "visible")
    for key in claim:
        if type(claim[key]) is not bool:
            raise ValueError(f"claim.{key}: specify true or false")
    scale = 1
    for row in [pi, *rows]:
        scale = lcm(scale, *(x.denominator for x in row))
        if scale.bit_length() > 512:
            return "unresolved", {"reason": "Common denominator exceeds 512 bits. Replay with a larger exact budget."}

    pairs = [[p * value for value in row] for p, row in zip(pi, rows, strict=True)]
    for j, mass in enumerate(pi):
        arrival = sum(row[j] for row in pairs)
        if arrival != mass:
            return "refuted", dict(stationary=False, state=j, before=str(mass), after=str(arrival),
                                   reason="Proposed law changes in one step. Check the initial distribution.")
    k = max(labels) + 1
    projected = [[Fraction(0) for _ in range(k)] for _ in range(k)]
    for i, a in enumerate(labels):
        for j, b in enumerate(labels):
            projected[a][b] += pairs[i][j]
    state = describe(pairs)
    observed = describe(projected)
    facts = dict(balanced=state["witness"] is None, visible=observed["witness"] is not None)
    mismatches = [key for key in facts if claim[key] != facts[key]]
    return ("refuted" if mismatches else "verified"), dict(
        stationary=True, state=state, observed=observed, mismatches=mismatches, **facts)
