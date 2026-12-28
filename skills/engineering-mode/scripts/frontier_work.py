"""Pure structural proposals on bounded, owner-selected term fragments. No repository or ledger access."""

from engine_io import encode, exact, key, pin, require
from work_shape import array, match, parse, signature

WIRE = "nyestack.frontier-wire/1"
PAGE = 32


def compare(sig, pattern, goal, fixed):
    """Return the first mismatch in argument order or a single injective renaming for the whole expression."""
    images, inverse, arguments = {}, {}, {}
    pending = [(pattern, goal, [])]
    while pending:
        left, right, path = pending.pop()
        target = right[0]
        if isinstance(left, dict):
            variable = left["variable"]
            if sig[target]["result"] != left["sort"]:
                return None, dict(path=path, conflict="variable-sort", variable=variable)
            if arguments.setdefault(variable, right) != right:
                return None, dict(path=path, conflict="shared-witness", variable=variable)
            continue
        source = left[0]
        if sig[source] != sig[target]:
            return None, dict(path=path, conflict="operation-signature")
        if source != target and (len(left) == 1 or source in fixed or target in fixed):
            return None, dict(path=path, conflict="constant" if len(left) == 1 else "fixed-operation")
        if images.setdefault(source, target) != target or inverse.setdefault(target, source) != source:
            return None, dict(path=path, conflict="inconsistent-operation-map")
        pending.extend((left[i], right[i], path + [i - 1]) for i in range(len(left) - 1, 0, -1))
    return dict(renames=[[a, b] for a, b in sorted(images.items()) if a != b],
                arguments=[[v, term] for v, term in sorted(arguments.items())]), None


def rigid(sig, values):
    indices = array(values, len(sig), "fixed")
    require(all(type(i) is int and 0 <= i < len(sig) for i in indices)
            and len(set(indices)) == len(indices), "fixed", "Use distinct in-range symbol indices.")
    return set(indices)


def search(fragment):
    """This worker sees a signature, a ground obligation and anonymous patterns in one visibility scope."""
    exact(fragment, "signature fixed goal patterns", "fragment")
    sig = signature(fragment["signature"])
    parse(sig, fragment["goal"], "fragment.goal")
    fixed = rigid(sig, fragment["fixed"])
    hits = []
    for i, pattern in enumerate(array(fragment["patterns"], PAGE, "fragment.patterns")):
        parse(sig, pattern, f"fragment.patterns[{i}]", variables={})
        witness, _ = compare(sig, pattern, fragment["goal"], fixed)
        if witness is not None:
            hits.append(dict(position=i, **witness))
    return hits


def solve(packet):
    exact(packet, "schema state cut intent ticket fragment", "assignment")
    require(packet["schema"] == WIRE and packet["state"] == "assigned", "assignment",
            "Use the assigned worker packet, never a status or a previous protocol.")
    for field in ("cut", "intent", "ticket"):
        pin(packet[field], field)
    return dict(schema=WIRE, action="return", cut=packet["cut"], intent=packet["intent"],
                ticket=packet["ticket"], hits=search(packet["fragment"]))


def check_hits(fragment, hits):
    """Validate offered substitutions independently, without trusting the worker's search or its completeness."""
    sig = fragment["signature"]
    last = -1
    for hit in array(hits, PAGE, "hits"):
        exact(hit, "position renames arguments", "hit")
        pos = hit["position"]
        require(type(pos) is int and last < pos < len(fragment["patterns"]), "hit.position",
                "Send each in-range candidate at most once, in input order.")
        last = pos
        forward = {}
        for pair in array(hit["renames"], 128, "hit.renames"):
            require(type(pair) is list and len(pair) == 2
                    and all(type(v) is int and 0 <= v < len(sig) for v in pair), "hit.renames",
                    "Use pairs of symbol numbers from the approved signature.")
            a, b = pair
            require(a not in fragment["fixed"] and b not in fragment["fixed"] and
                    a != b and a not in forward and sig[a]["args"] and sig[a] == sig[b], "hit.renames",
                    "Map only compatible operations. Keep constants and argument order fixed.")
            forward[a] = b
        seen = set()

        def rename(term):
            if isinstance(term, dict):
                return term
            op = term[0]
            seen.add(op)
            return [forward.get(op, op), *(rename(child) for child in term[1:])]

        pattern = rename(fragment["patterns"][pos])
        require(forward.keys() <= seen and len({forward.get(v, v) for v in seen}) == len(seen),
                "hit.renames", "Use every proposed symbol map and keep distinct operations distinct.")
        env = {}
        require(match(sig, pattern, fragment["goal"], env), "hit.arguments",
                "Preserve every occurrence of the same argument in the requested observation.")
        expected = dict(position=pos, arguments=[[v, env[v]] for v in sorted(env)],
                        renames=[[a, forward[a]] for a in sorted(forward)])
        require(encode(hit) == encode(expected), "hit", "Return the exact ordered substitutions and symbol pairs.")
    return key(hits)
