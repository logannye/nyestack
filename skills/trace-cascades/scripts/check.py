"""Reconstruct a progressive threshold cascade from its seeds and directed weights."""

from science import array, fields, integer


MAX_CONTRIBUTORS = 4096


def nodes(values, path, size):
    result = set()
    for i, value in enumerate(array(values, path, 0, size)):
        at = f"{path}[{i}]"
        node = integer(value, at, 0, size - 1)
        if node in result:
            raise ValueError(f"{at}: remove repeated node {node}")
        result.add(node)
    return result


def check(problem, evidence):
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to replay from the frozen seeds")
    system = fields(problem["system"], "system", "version", "kind", "thresholds", "weights", "seeds")
    integer(system["version"], "system.version", 1, 1)
    if system["kind"] != "threshold":
        raise ValueError('system.kind: supply "threshold" for progressive weighted activation')
    thresholds = array(system["thresholds"], "system.thresholds", 1, 256)
    size = len(thresholds)
    weights = array(system["weights"], "system.weights", size, size)
    for i, threshold in enumerate(thresholds):
        integer(threshold, f"system.thresholds[{i}]", 1, 10**9)
        path = f"system.weights[{i}]"
        for j, value in enumerate(array(weights[i], path, size, size)):
            integer(value, f"{path}[{j}]", 0, 10**9)
    active = nodes(system["seeds"], "system.seeds", size)
    claim = fields(problem["claim"], "claim", "active")
    expected = nodes(claim["active"], "claim.active", size)

    waves = [sorted(active)]
    totals = [0] * size
    activations = []
    links = 0
    while waves[-1]:
        for sender in waves[-1]:
            for target, weight in enumerate(weights[sender]):
                totals[target] += weight
        ready = [j for j in range(size) if j not in active and totals[j] >= thresholds[j]]
        if not ready:
            break
        for j in ready:
            parents = [i for i in range(size) if i in active and weights[i][j]]
            links += len(parents)
            if links > MAX_CONTRIBUTORS:
                return "unresolved", {
                    "reason": f"Activation witnesses exceed {MAX_CONTRIBUTORS} contributor links. "
                              "Replay the full system with a larger witness budget."
                }
            activations.append(dict(node=j, wave=len(waves), contributors=parents,
                                    weight=totals[j], threshold=thresholds[j]))
        active.update(ready)
        waves.append(ready)

    blocked = [dict(node=j, weight=totals[j], shortfall=thresholds[j] - totals[j])
               for j in range(size) if j not in active]
    details = dict(active=sorted(active), waves=waves, activations=activations, blocked=blocked)
    if expected != active:
        return "refuted", dict(details, missing=sorted(active - expected), extra=sorted(expected - active))
    return "verified", details
