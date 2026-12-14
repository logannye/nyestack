"""Compare two deterministic publication policies on the same rule table."""

from science import array, fields, integer, rational


def orbit(start, successor):
    seen = {}
    path = []
    while start not in seen:
        seen[start] = len(path)
        path.append(start)
        start = successor[start]
    split = seen[start]
    return path[:split], path[split:]


def feedback(start, responses, update):
    successor = [row[action] for row, action in zip(update, responses)]
    prefix, cycle = orbit(start, successor)
    cycles = []
    visited = set()
    for rule in range(len(successor)):
        if rule not in visited:
            tail, ring = orbit(rule, successor)
            if ring[0] not in visited:
                pivot = ring.index(min(ring))
                cycles.append(ring[pivot:] + ring[:pivot])
            visited.update(tail + ring)
    return dict(successor=successor, cycles=sorted(cycles), fixed=[i for i, j in enumerate(successor) if i == j],
                prefix=prefix, cycle=cycle, period=len(cycle),
                trace=[[r, responses[r], successor[r]] for r in prefix + cycle])


def check(problem, evidence):
    s = fields(problem["system"], "system", "version", "kind", "initial", "hidden", "disclosed", "update", "proxy")
    integer(s["version"], "system.version", 1, 1)
    if s["kind"] != "observer":
        raise ValueError("system.kind: use observer for a finite disclosure study")
    n = len(array(s["disclosed"], "system.disclosed", 1, 128))
    m = len(array(s["proxy"], "system.proxy", 1, 128))
    start = integer(s["initial"], "system.initial", 0, n - 1)
    hidden = integer(s["hidden"], "system.hidden", 0, m - 1)
    for r, action in enumerate(s["disclosed"]):
        integer(action, f"system.disclosed[{r}]", 0, m - 1)
    for r, row in enumerate(array(s["update"], "system.update", n, n)):
        for a, target in enumerate(array(row, f"system.update[{r}]", m, m)):
            integer(target, f"system.update[{r}][{a}]", 0, n - 1)
    proxy = [rational(v, f"system.proxy[{i}]") for i, v in enumerate(s["proxy"])]
    claim = fields(problem["claim"], "claim", "hidden_period", "disclosed_period", "diverges")
    for key in ("hidden_period", "disclosed_period"):
        integer(claim[key], "claim." + key, 1, n)
    if type(claim["diverges"]) is not bool:
        raise ValueError("claim.diverges: specify true or false for a reachable proxy rise with target loss")

    paths = {"hidden": feedback(start, [hidden] * n, s["update"]),
             "disclosed": feedback(start, s["disclosed"], s["update"])}
    fields(evidence, "evidence", "audit")
    audit = [None if x is None else rational(x, f"evidence.audit[{i}]")
             for i, x in enumerate(array(evidence["audit"], "evidence.audit", m, m))]
    mismatches = [k + "_period" for k, path in paths.items() if path["period"] != claim[k + "_period"]]
    missing = set()
    witness = None
    for rule, a, following in paths["disclosed"]["trace"]:
        b = s["disclosed"][following]
        if proxy[a] < proxy[b]:
            if audit[a] is None or audit[b] is None:
                missing.update(i for i in (a, b) if audit[i] is None)
            elif audit[a] > audit[b] and witness is None:
                witness = dict(rules=[rule, following], responses=[a, b],
                               proxy=[str(proxy[a]), str(proxy[b])], audit=[str(audit[a]), str(audit[b])])
    diverges = None if missing and witness is None else witness is not None
    if diverges is not None and diverges != claim["diverges"]:
        mismatches.append("diverges")
    status = "refuted" if mismatches else "unresolved" if diverges is None else "verified"
    return status, dict(**paths, diverges=diverges, witness=witness, missing_on_rises=sorted(missing),
                        mismatches=mismatches)
