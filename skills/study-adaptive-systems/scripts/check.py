"""Replay a finite joint update under learning, single-coordinate clamps and a policy clock."""

from itertools import product
from math import prod

from science import array, fields, integer


LIMIT = 1024
POLICY = 1
TOPOLOGY = 3


def model(system):
    fields(system, "system", "version", "kind", "shape", "initial", "next")
    integer(system["version"], "system.version", 1, 1)
    if system["kind"] != "adaptive":
        raise ValueError("system.kind: use adaptive for a joint update table")
    shape = array(system["shape"], "system.shape", 4, 4)
    for i, size in enumerate(shape):
        integer(size, f"system.shape[{i}]", 1, LIMIT)
    size = prod(shape)
    if size > LIMIT:
        raise ValueError(f"system.shape: supply a model with at most {LIMIT} joint states")

    def state(row, path):
        array(row, path, 4, 4)
        return tuple(integer(x, f"{path}[{i}]", 0, shape[i] - 1) for i, x in enumerate(row))

    initial = state(system["initial"], "system.initial")
    rows = array(system["next"], "system.next", size, size)
    states = product(*(range(n) for n in shape))
    return initial, {s: state(rows[i], f"system.next[{i}]") for i, s in enumerate(states)}


def orbit(initial, table, freeze=None, force=None):
    path = []
    seen = {}
    current = initial
    phase = 0
    result = {}
    while (current, phase) not in seen:
        if len(path) == LIMIT:
            return dict(result, trace=path, reason=f"Policy clock still open after {LIMIT} ticks. "
                        "Supply the shortest repeating schedule or check a larger bound separately.")
        seen[current, phase] = len(path)
        path.append(list(current))
        successor = list(table[current])
        if freeze is not None:
            successor[freeze] = initial[freeze]
        if force is not None:
            phase = (phase + 1) % len(force)
            if successor[POLICY] != force[phase] and "first_mismatch" not in result:
                result["first_mismatch"] = dict(tick=len(path), proposed=successor[POLICY], forced=force[phase])
            successor[POLICY] = force[phase]
        current = tuple(successor)
    start = seen[current, phase]
    return dict(result, prefix=path[:start], cycle=path[start:], period=len(path) - start)


def check(problem, evidence):
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to replay the update table")
    initial, table = model(problem["system"])
    environments, policies, _, _ = problem["system"]["shape"]
    claim = problem["claim"]
    details = orbit(initial, table)
    details["frozen_policy"] = orbit(initial, table, freeze=POLICY)
    details["frozen_topology"] = orbit(initial, table, freeze=TOPOLOGY)

    if isinstance(claim, dict) and "force" in claim:
        fields(claim, "claim", "force", "realizable")
        if type(claim["realizable"]) is not bool:
            raise ValueError("claim.realizable: supply true or false for autonomous generation of the schedule")
        force = array(claim["force"], "claim.force", 1, LIMIT)
        for i, policy in enumerate(force):
            integer(policy, f"claim.force[{i}]", 0, policies - 1)
        if force[0] != initial[POLICY]:
            raise ValueError("claim.force[0]: start with the initial policy for a matched comparison")
        forced = orbit(initial, table, force=force)
        details["forced"] = forced
        if "first_mismatch" not in forced and "cycle" not in forced:
            details["reason"] = forced["reason"]
            return "unresolved", details
        details["realizable"] = "first_mismatch" not in forced
        matches = details["realizable"] == claim["realizable"]
    elif isinstance(claim, dict) and "safe" in claim:
        fields(claim, "claim", "safe")
        safe = set()
        for i, x in enumerate(array(claim["safe"], "claim.safe", 0, environments)):
            integer(x, f"claim.safe[{i}]", 0, environments - 1)
            if x in safe:
                raise ValueError(f"claim.safe[{i}]: remove the duplicate environment")
            safe.add(x)
        for run in (details, details["frozen_policy"], details["frozen_topology"]):
            path = run["prefix"] + run["cycle"]
            run["first_exit"] = next((i for i, s in enumerate(path) if s[0] not in safe), None)
        matches = details["first_exit"] is None
    else:
        fields(claim, "claim", "period")
        matches = details["period"] == integer(claim["period"], "claim.period", 1, LIMIT)
    return ("verified" if matches else "refuted"), details
