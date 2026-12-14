"""Exact support of each state and command row on independent symmetric boxes."""

from cybernetics import linear, matrix, mm, mv, show, sub, eye
from science import fields, array


def extent(row, radii):
    return sum(abs(a) * r for a, r in zip(row, radii, strict=True))


def corner(row, radii):
    return [r if a >= 0 else -r for a, r in zip(row, radii, strict=True)]


def command_rows(s):
    return [[-x for x in row + gain] for row, gain in zip(mm(s.K, s.C), s.K, strict=True)]


def state_rows(s, a, b):
    feedback = mm(b, s.K)
    correction = mm(feedback, s.C)
    if s.delay:
        physical = [left + [-x for x in right] for left, right in zip(a, correction, strict=True)]
    else:
        physical = sub(a, correction)
    return [row + [-x for x in noise] + unit
            for row, noise, unit in zip(physical, feedback, eye(s.n), strict=True)]


def witness(s, a, b, kind, index, row, box):
    values = corner(row, box)
    if kind == "action":
        old, v = values[:s.n], values[s.n:]
        x, w = old, [0] * s.n
    else:
        x = values[:s.n]
        old = values[s.n:2*s.n] if s.delay else x
        v, w = values[-s.n-s.p:-s.n], values[-s.n:]
    y = [c + e for c, e in zip(mv(s.C, old), v, strict=True)]
    u = [-z for z in mv(s.K, y)]
    nxt = [f + g + e for f, g, e in zip(mv(a, x), mv(b, u), w, strict=True)]
    result = dict(bound=kind, component=index, x=x, v=v, w=w, command=u, next=nxt)
    if s.delay:
        result["previous"] = old
    return result


def check(problem, evidence):
    fields(problem, "problem", "system", "claim")
    s = linear(problem["system"])
    claim = fields(problem["claim"], "claim", "invariant", "vertices")
    if type(claim["invariant"]) is not bool:
        raise ValueError("claim.invariant: specify true or false for joint state and command containment")
    plants = [(s.A, s.B)]
    for i, plant in enumerate(array(claim["vertices"], "claim.vertices", 0, 15)):
        name = f"claim.vertices[{i}]"
        fields(plant, name, "A", "B")
        plants.append((matrix(plant["A"], name + ".A", s.n, s.n),
                       matrix(plant["B"], name + ".B", s.n, s.m)))
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: use true to recompute all extremal inputs")

    controls = command_rows(s)
    inputs = s.state + s.noise
    states = s.state * (1 + s.delay) + s.noise + s.disturbance
    command_max = [extent(row, inputs) for row in controls]
    peaks = []
    violation = None
    for vertex, (a, b) in enumerate(plants):
        rows = state_rows(s, a, b)
        peaks.append([extent(row, states) for row in rows])
        for kind, axes, box, maxima, limits in (
                ("action", controls, inputs, command_max, s.action),
                ("state", rows, states, peaks[-1], s.state)):
            for j, (value, limit) in enumerate(zip(maxima, limits, strict=True)):
                if value > limit and violation is None:
                    violation = witness(s, a, b, kind, j, axes[j], box)
                    violation.update(vertex=vertex, peak=value, limit=limit)
    state_max = list(map(max, zip(*peaks, strict=True)))
    detail = dict(invariant=violation is None, state_max=state_max, action_max=command_max,
                  state_by_vertex=peaks, delay=s.delay)
    if violation:
        detail["violation"] = violation
    if detail["invariant"] != claim["invariant"]:
        detail["reason"] = ("A legal corner exceeds its limit" if violation else
                            "All rows satisfy the bounds at every vertex")
        return "refuted", show(detail)
    return "verified", show(detail)
