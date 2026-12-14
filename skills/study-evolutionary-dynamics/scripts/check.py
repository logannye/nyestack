"""Reconstruct both terms of the Price equation for one finite ancestry table."""

from science import array, fields, integer, rational


def population(values, path):
    return [rational(value, f"{path}[{i}]") for i, value in enumerate(array(values, path, 1, 256))]


def oversized(*values):
    return any(max(x.numerator.bit_length(), x.denominator.bit_length()) > 1024 for x in values)


def check(problem, evidence):
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to replay the full ancestry table")
    system = fields(problem["system"], "system", "version", "kind", "before", "after", "parents")
    integer(system["version"], "system.version", 1, 1)
    if system["kind"] != "ancestry":
        raise ValueError('system.kind: supply "ancestry" for one population transition')
    before = population(system["before"], "system.before")
    after = population(system["after"], "system.after")
    n, m = len(before), len(after)
    parents = array(system["parents"], "system.parents", m, m)
    counts = [0] * n
    missing = []
    for j, index in enumerate(parents):
        if index is None:
            missing.append(j)
        else:
            counts[integer(index, f"system.parents[{j}]", 0, n - 1)] += 1
    claim = fields(problem["claim"], "claim", "between", "within")
    expected = {key: rational(claim[key], "claim." + key) for key in ("between", "within")}

    old, new = sum(before) / n, sum(after) / m
    change = new - old
    limit = "Exact result exceeds 1024 bits per part. Replay with a wider exact checker."
    if oversized(old, new, change):
        return "unresolved", {"reason": limit}
    details = dict(before_mean=str(old), after_mean=str(new), change=str(change))
    if missing:
        reason = f"system.parents[{missing[0]}]: recover each missing parent before attributing the change"
        return "unresolved", dict(details, missing=missing, reason=reason)

    weighted = sum(count * value for count, value in zip(counts, before, strict=True)) / m
    between = weighted - old
    deltas = [child - before[i] for child, i in zip(after, parents, strict=True)]
    within = sum(deltas) / m
    if between + within != change:
        raise ArithmeticError("Price terms do not reconcile. Inspect the checker before using this result.")
    if oversized(weighted, between, within):
        return "unresolved", dict(details, reason=limit)
    actual = dict(between=between, within=within)
    details.update(parent_mean=str(weighted), between=str(between), within=str(within), counts=counts,
                   extinct=[i for i, count in enumerate(counts) if not count],
                   changed=[j for j, delta in enumerate(deltas) if delta])
    mismatches = [key for key in expected if actual[key] != expected[key]]
    if mismatches:
        return "refuted", dict(details, mismatches=mismatches)
    return "verified", details
