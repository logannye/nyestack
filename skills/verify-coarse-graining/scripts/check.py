"""Check exact controlled lumpability and return a quotient or separating pair."""

from fractions import Fraction

from interactions import kernel
from science import array, fields, integer


def partition(system, size, spec):
    if isinstance(spec, str):
        if system["kind"] != "agents" or spec not in ("count", "count-links"):
            raise ValueError("claim.partition: supply a list of block IDs or, for agents, count or count-links")
        n = len(system["inputs"])
        features = []
        for state in range(size):
            bits = format(state, f"0{n}b")
            key = [bits.count("1")]
            if spec == "count-links":
                key.append(sum(x != y for x, y in zip(bits, bits[1:] + bits[:1])))
            features.append(tuple(key))
        ids = {key: i for i, key in enumerate(sorted(set(features)))}
        return [ids[key] for key in features], list(ids)

    groups = array(spec, "claim.partition", size, size)
    for i, group in enumerate(groups):
        integer(group, f"claim.partition[{i}]", 0, size - 1)
    if max(groups) + 1 != len(set(groups)):
        raise ValueError("claim.partition: renumber nonempty blocks consecutively starting at zero")
    return groups, None


def project(weights, groups, count):
    totals = [0] * count
    for block, weight in zip(groups, weights, strict=True):
        totals[block] += weight
    return totals


def reduce_chain(model, groups, count):
    """Compare each state with its block representative under every enabled action."""
    reps = [None] * count
    rows = [[] for _ in range(count)]
    for i, block in enumerate(groups):
        if reps[block] is None:
            reps[block] = i
            rows[block] = [
                {"action": a, "reward": model.rewards[i][a],
                 "weights": project(model.rows[i][a], groups, count)}
                for a in sorted(model.rows[i])
            ]
            continue

        first = reps[block]
        pair = {"states": [first, i], "block": block}
        if model.labels[first] != model.labels[i]:
            return {"witness": dict(pair, kind="label", values=[model.labels[first], model.labels[i]])}
        if model.rows[first].keys() != model.rows[i].keys():
            menus = [sorted(model.rows[s]) for s in pair["states"]]
            return {"witness": dict(pair, kind="actions", values=menus)}
        for reference in rows[block]:
            action = reference["action"]
            reward = model.rewards[i][action]
            if reference["reward"] != reward:
                return {"witness": dict(pair, kind="reward", action=action, values=[reference["reward"], reward])}
            current = project(model.rows[i][action], groups, count)
            for dest, (x, y) in enumerate(zip(reference["weights"], current, strict=True)):
                if x != y:
                    values = [str(Fraction(w, model.scale)) for w in (x, y)]
                    return {"witness": dict(pair, kind="mass", action=action, destination=dest,
                                            weights=[x, y], scale=model.scale, values=values)}

    return {"quotient": {"version": 1, "kind": "chain", "scale": model.scale, "rows": rows,
                         "labels": [model.labels[i] for i in reps]}}


def check(problem, evidence):
    claim = fields(problem["claim"], "claim", "partition", "exact")
    if type(claim["exact"]) is not bool:
        raise ValueError("claim.exact: use true for an exact reduction or false for an obstruction")
    fields(evidence, "evidence", "recompute")
    if evidence["recompute"] is not True:
        raise ValueError("evidence.recompute: supply true to check the whole partition")

    model = kernel(problem["system"])
    groups, features = partition(problem["system"], model.size, claim["partition"])
    count = max(groups) + 1
    result = reduce_chain(model, groups, count)
    exact = "quotient" in result
    details = dict(result, exact=exact, blocks=count, partition=groups)
    if features is not None:
        details["features"] = features
    return ("verified" if exact == claim["exact"] else "refuted"), details
