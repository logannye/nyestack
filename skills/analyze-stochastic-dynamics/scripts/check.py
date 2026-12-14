"""Exact recurrence, stationarity and eventual first passage under one fixed action."""

from collections import deque
from fractions import Fraction
from math import gcd

from interactions import kernel
from science import array, fields, integer, rational


LIMIT = 64


def distances(edges, source):
    depth = {source: 0}
    todo = deque([source])
    while todo:
        i = todo.popleft()
        for j in edges[i]:
            if j not in depth:
                depth[j] = depth[i] + 1
                todo.append(j)
    return depth


def closed_classes(edges, reach):
    classes = []
    for i, depth in enumerate(reach):
        # A state is recurrent precisely when all states it can reach can return.
        if i == min(depth) and all(i in reach[j] for j in depth):
            period = gcd(*(depth[u] + 1 - depth[v] for u in depth for v in edges[u]))
            classes.append({"states": sorted(depth), "period": period})
    return classes


def solve(matrix):
    """Two right hand sides share the transient block."""
    for k in range(len(matrix)):
        pivot = next((i for i in range(k, len(matrix)) if matrix[i][k]), None)
        if pivot is None:
            raise ArithmeticError("singular transient block: recheck reachability and stopping states")
        matrix[k], matrix[pivot] = matrix[pivot], matrix[k]
        divisor = matrix[k][k]
        row = [v / divisor for v in matrix[k]]
        matrix[k] = row
        for i, other in enumerate(matrix):
            if i != k and other[k]:
                matrix[i] = [x - other[k] * y for x, y in zip(other, row, strict=True)]
    return [r[-2:] for r in matrix]


def passage(rows, scale, reach, targets, start):
    # Stop on entry to the target or to states from which a hit is impossible.
    unknown = [i for i, seen in enumerate(reach) if i not in targets and targets.intersection(seen)]
    system = []
    for i in unknown:
        coeff = [scale * (i == j) - rows[i][j] for j in unknown]
        system.append(list(map(Fraction, coeff + [sum(rows[i][j] for j in targets), scale])))
    hit = [Fraction(i in targets) for i in range(len(rows))]
    time = [Fraction(0)] * len(rows)
    for i, solution in zip(unknown, solve(system), strict=True):
        hit[i], time[i] = solution
    for i in unknown:
        p = sum(w * hit[j] for j, w in enumerate(rows[i]))
        t = sum(w * time[j] for j, w in enumerate(rows[i]))
        if not (0 <= hit[i] <= 1 and time[i] >= 1 and p == scale * hit[i] and t == scale * (time[i] - 1)):
            raise ArithmeticError("first-passage residual: recheck transitions and stopping states")
    return hit[start], str(time[start]) if hit[start] == 1 else "infinite"


def parse(claim, size):
    if not isinstance(claim, dict):
        raise ValueError("claim: supply an action and one of unique, converges, stationary or a hit query")
    for flag in ("unique", "converges"):
        if flag in claim:
            fields(claim, "claim", "action", flag)
            if type(claim[flag]) is not bool:
                raise ValueError(f"claim.{flag}: state the expected result as true or false")
            return flag, claim[flag]
    if "stationary" in claim:
        fields(claim, "claim", "action", "stationary")
        data = array(claim["stationary"], "claim.stationary", size, size)
        law = [rational(x, f"claim.stationary[{i}]") for i, x in enumerate(data)]
        if min(law) < 0 or sum(law) != 1:
            raise ValueError("claim.stationary: use nonnegative masses summing to one")
        return "stationary", law
    fields(claim, "claim", "action", "initial", "targets", "hit")
    integer(claim["initial"], "claim.initial", 0, size - 1)
    targets = array(claim["targets"], "claim.targets", 1, size)
    for k, state in enumerate(targets):
        integer(state, f"claim.targets[{k}]", 0, size - 1)
    if len(targets) != len(set(targets)):
        raise ValueError("claim.targets: list each target state once")
    value = rational(claim["hit"], "claim.hit")
    if not 0 <= value <= 1:
        raise ValueError("claim.hit: supply an eventual probability between zero and one")
    return "hit", value


def check(problem, evidence):
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to replay the fixed chain")
    model = kernel(problem["system"])
    claim = problem["claim"]
    query, expected = parse(claim, model.size)
    action = integer(claim["action"], "claim.action", 0, 7)
    for i, menu in enumerate(model.rows):
        if action not in menu:
            raise ValueError(f"claim.action: {action} unavailable at state {i}. Choose one action enabled everywhere")
    if model.size > LIMIT:
        return "unresolved", {"reason": f"Chain has {model.size} states. Verify a reduction to at most {LIMIT}."}

    rows = [menu[action] for menu in model.rows]
    edges = [[j for j, w in enumerate(row) if w] for row in rows]
    reach = [distances(edges, i) for i in range(model.size)]
    classes = closed_classes(edges, reach)
    unique = len(classes) == 1
    details = dict(action=action, classes=classes, unique=unique, converges=unique and classes[0]["period"] == 1)

    if query == "stationary":
        image = [sum(m * w for m, w in zip(expected, column, strict=True)) / model.scale for column in zip(*rows)]
        matches = expected == image
        details.update(stationary=matches, image=list(map(str, image)))
    elif query == "hit":
        start, targets = claim["initial"], set(claim["targets"])
        value, mean = passage(rows, model.scale, reach, targets, start)
        matches = value == expected
        reachable = [i for i, c in enumerate(classes) if c["states"][0] in reach[start]]
        details.update(initial=start, targets=sorted(targets), hit=str(value), mean_ticks=mean,
                       reachable_classes=reachable)
    else:
        matches = details[query] == expected
    return ("verified" if matches else "refuted"), details
