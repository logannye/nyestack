"""Find the earliest directed opportunity through timed contacts or scheduled reads."""

from interactions import population
from science import array, fields, integer


def query(claim, n, limit):
    fields(claim, "claim", "source", "target", "deadline", "possible")
    if type(claim["possible"]) is not bool:
        raise ValueError("claim.possible: state the expected path existence as true or false")
    return (integer(claim["source"], "claim.source", 0, n - 1),
            integer(claim["target"], "claim.target", 0, n - 1),
            integer(claim["deadline"], "claim.deadline", 0, limit))


def outcome(target, frontier, tail, columns):
    path = []
    while tail is not None:
        step, tail = tail
        path.append(step)
    arrival = frontier[target]
    return {"possible": arrival is not None, "arrival": arrival, "frontier": frontier,
            "columns": columns, "path": path[::-1] if arrival is not None else None}


def contacts(system, claim):
    fields(system, "system", "kind", "version", "nodes", "events")
    integer(system["version"], "system.version", 1, 1)
    n = integer(system["nodes"], "system.nodes", 1, 256)
    source, target, deadline = query(claim, n, 10**9)
    events = array(system["events"], "system.events", 0, 4096)
    for i, event in enumerate(events):
        at = f"system.events[{i}]"
        sender, receiver, start, end = array(event, at, 4, 4)
        integer(sender, at + "[0]", 0, n - 1)
        integer(receiver, at + "[1]", 0, n - 1)
        integer(start, at + "[2]", 0, 10**9 - 1)
        integer(end, at + "[3] (arrival must follow departure)", start + 1, 10**9)

    frontier, paths = [None] * n, [None] * n
    frontier[source] = 0
    for event in sorted(events, key=lambda e: (e[2], e[3], e[0], e[1])):
        sender, receiver, start, end = event
        if end > deadline or frontier[sender] is None or frontier[sender] > start:
            continue
        if frontier[receiver] is None or end < frontier[receiver]:
            frontier[receiver] = end
            paths[receiver] = event, paths[sender]
    return outcome(target, frontier, paths[target], ["sender", "receiver", "departure", "arrival"])


def dependencies(inputs, rule):
    """Keep input positions whose individual flip can change at least one output."""
    active = []
    for i, sender in enumerate(inputs):
        mask = 1 << (len(inputs) - 1 - i)
        if any(y != rule[j ^ mask] for j, y in enumerate(rule)):
            active.append(sender)
    return active


def agents(system, claim):
    model = population(system)
    source, target, deadline = query(claim, model.n, 128)
    parents = [dependencies(row, rule) for row, rule in zip(model.inputs, model.rules)]
    frontier = [None] * model.n
    frontier[source] = 0
    paths = {source: None}
    witness = None
    serial = model.schedule not in ("parallel", "random")
    order = model.schedule if serial else range(model.n)
    can_wait = model.schedule == "random" and model.n > 1
    for tick in range(1, deadline + 1):
        # Sweeps read in place. A single site can retain its bit if another site updates.
        before = paths
        if not serial:
            paths = before.copy() if can_wait else {}
        for index, receiver in enumerate(order):
            sender = next((x for x in parents[receiver] if x in before), None)
            if sender is not None:
                slot = index + 1 if serial else 1
                paths[receiver] = [sender, receiver, tick, slot], before[sender]
            elif serial:
                paths.pop(receiver, None)
        for site, path in paths.items():
            if frontier[site] is None:
                frontier[site] = tick
                if site == target:
                    witness = path
    return outcome(target, frontier, witness, ["sender", "receiver", "tick", "slot"])


def check(problem, evidence):
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to replay the original interaction network")
    system, claim = problem["system"], problem["claim"]
    if system.get("kind") == "contacts":
        details = contacts(system, claim)
    elif system.get("kind") == "agents":
        details = agents(system, claim)
    else:
        raise ValueError("system.kind: supply contacts or agents for a temporal path")
    return ("verified" if details["possible"] == claim["possible"] else "refuted"), details
