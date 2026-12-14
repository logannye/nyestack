"""Calculate collective event probabilities under one fixed intervention."""

from fractions import Fraction

from interactions import kernel
from science import array, fields, integer, rational


EDGE_STEPS = 524288


def interval(value):
    if isinstance(value, dict):
        fields(value, "claim.probability", "min", "max")
        low = rational(value["min"], "claim.probability.min")
        high = rational(value["max"], "claim.probability.max")
    else:
        low = high = rational(value, "claim.probability")
    if not 0 <= low <= high <= 1:
        raise ValueError("claim.probability: use a probability or ordered inclusive bounds in [0,1]")
    return low, high


def event_law(edges, scale, start, targets, horizon):
    """Paths with no exit end either inside since first entry or outside without ever entering."""
    mass = [0] * len(edges)
    mass[start] = 1
    unbroken = mass.copy()
    for _ in range(horizon):
        total = [0] * len(edges)
        kept = [0] * len(edges)
        for i, row in enumerate(edges):
            if mass[i] == 0:
                continue
            for j, weight in row:
                total[j] += mass[i] * weight
                if i not in targets or j in targets:
                    kept[j] += unbroken[i] * weight
        mass, unbroken = total, kept

    denominator = scale ** horizon
    endpoint = sum(mass[i] for i in targets)
    persist = sum(unbroken[i] for i in targets)
    never = sum(unbroken) - persist
    return {
        "hit": Fraction(denominator - never, denominator),
        "endpoint": Fraction(endpoint, denominator),
        "persist": Fraction(persist, denominator),
    }


def check(problem, evidence):
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to replay the frozen collective claim")
    law = kernel(problem["system"])
    claim = fields(problem["claim"], "claim", "initial", "targets", "action", "horizon", "event", "probability")
    initial = integer(claim["initial"], "claim.initial", 0, law.size - 1)
    action = integer(claim["action"], "claim.action", 0, 7)
    horizon = integer(claim["horizon"], "claim.horizon", 0, 128)
    event = claim["event"]
    if event not in ("hit", "endpoint", "persist"):
        raise ValueError("claim.event: choose hit, endpoint or persist")
    low, high = interval(claim["probability"])
    targets = set()
    for i, state in enumerate(array(claim["targets"], "claim.targets", 1, law.size)):
        integer(state, f"claim.targets[{i}]", 0, law.size - 1)
        if state in targets:
            raise ValueError(f"claim.targets[{i}]: remove repeated state {state}")
        targets.add(state)

    edges = []
    for i, options in enumerate(law.rows):
        if action not in options:
            raise ValueError(f"claim.action: {action} unavailable at state {i}. Choose one action enabled everywhere")
        edges.append([(j, w) for j, w in enumerate(options[action]) if w])
    work = horizon * sum(len(row) for row in edges)
    if work > EDGE_STEPS:
        return "unresolved", {
            "reason": f"{work} edge steps exceed {EDGE_STEPS}. Verify a smaller model preserving the event."
        }
    result = event_law(edges, law.scale, initial, targets, horizon)
    actual = result[event]
    details = {name: str(value) for name, value in result.items()}
    details.update(event=event, probability=str(actual), horizon=horizon, action=action,
                   initial=initial, targets=sorted(targets), bounds=[str(low), str(high)])
    if not low <= actual <= high:
        return "refuted", dict(details, reason=f"{event} probability {actual} falls outside [{low}, {high}].")
    return "verified", details
