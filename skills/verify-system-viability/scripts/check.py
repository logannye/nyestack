"""Greatest controlled invariant, with a selector inside and descending replies outside."""

from interactions import kernel
from science import array, fields, integer


def subset(items, path, size, minimum=1):
    values = [integer(v, f"{path}[{i}]", 0, size - 1)
              for i, v in enumerate(array(items, path, minimum, size))]
    if len(set(values)) != len(values):
        raise ValueError(f"{path}: give each state index only once")
    return set(values)


def game(system):
    if system.get("kind") in ("chain", "agents"):
        law = kernel(system)
        rows = [{a: {j for j, w in enumerate(weights) if w > 0} for a, weights in row.items()}
                for row in law.rows]
        return rows, True
    fields(system, "system", "version", "kind", "observe", "rows")
    integer(system["version"], "system.version", 1, 1)
    if system["kind"] != "game":
        raise ValueError("system.kind: choose game, chain or agents")
    size = len(array(system["rows"], "system.rows", 1, 256))
    labels = array(system["observe"], "system.observe", size, size)
    for i, label in enumerate(labels):
        integer(label, f"system.observe[{i}]", 0, 10**6)
    rows = []
    for i, row in enumerate(system["rows"]):
        path = f"system.rows[{i}]"
        options = {}
        for j, entry in enumerate(array(row, path, 1, 8)):
            pos = f"{path}[{j}]"
            fields(entry, pos, "action", "successors")
            a = integer(entry["action"], pos + ".action", 0, 7)
            if a in options:
                raise ValueError(f"{pos}.action: list each enabled action once")
            options[a] = subset(entry["successors"], pos + ".successors", size)
        rows.append(options)
    return rows, len(set(labels)) == size


def solve(rows, safe):
    live = safe.copy()
    ranks = [None if x in safe else 0 for x in range(len(rows))]
    replies = [[] for _ in rows]
    policy = [None] * len(rows)
    depth = 0
    while live:
        removed = set()
        depth += 1
        for x in live:
            action = min((a for a, targets in rows[x].items() if targets <= live), default=None)
            policy[x] = action
            if action is None:
                removed.add(x)
                ranks[x] = depth
                replies[x] = [{"action": a, "successor": min(targets - live)}
                              for a, targets in sorted(rows[x].items())]
        if not removed:
            break
        live.difference_update(removed)
    return live, policy, ranks, replies


def check(problem, evidence):
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to rebuild the viable region")
    rows, visible = game(problem["system"])
    claim = problem["claim"]
    fixed = isinstance(claim, dict) and "action" in claim
    fields(claim, "claim", "initial", "safe", "possible", *(["action"] if fixed else []))
    initial = subset(claim["initial"], "claim.initial", len(rows))
    safe = subset(claim["safe"], "claim.safe", len(rows), 0)
    if type(claim["possible"]) is not bool:
        raise ValueError("claim.possible: state true or false for indefinite containment")
    if fixed:
        a = integer(claim["action"], "claim.action", 0, 7)
        for x, row in enumerate(rows):
            if a not in row:
                raise ValueError(f"claim.action: {a} unavailable at state {x}. Choose an action enabled everywhere")
        rows = [{a: row[a]} for row in rows]
    if not visible and not fixed:
        return "unresolved", {"reason": "Observation aliases states. Use information sets for indefinite safety "
                                        "or verify-regulation for a bounded deadline."}
    live, policy, ranks, replies = solve(rows, safe)
    lost = sorted(initial - live)
    details = {"possible": not lost, "kernel": sorted(live), "policy": policy, "ranks": ranks,
               "replies": replies, "excluded_initial": lost, "action": claim.get("action")}
    return ("verified" if details["possible"] == claim["possible"] else "refuted"), details
