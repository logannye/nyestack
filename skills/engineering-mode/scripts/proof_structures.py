"""Suggest shared, sorted patterns for method_work. No proof or permission is inferred."""

from engine_io import exact, key, pin, require
from method_work import profile
from work_shape import array, fill, flat, match, parse, signature

SCHEMA = "nyestack.abstraction/1"


def example(row, sig, location):
    exact(row, "reference profile goal ports", location)
    pin(row["reference"], location + ".reference")
    profile(row["profile"], location + ".profile")
    parse(sig, row["goal"], location + ".goal")
    for i, term in enumerate(array(row["ports"], 16, location + ".ports")):
        parse(sig, term, f"{location}.ports[{i}]")
    return [row["goal"], *row["ports"]]


def common(sig, rows):
    # The entire column of disagreements determines a variable, including across ports.
    # Distinguish disagreements at two occurrences even if one example shares a witness.
    columns = {}
    bindings = []

    def visit(nodes):
        op = nodes[0][0]
        require(all(sig[node[0]]["result"] == sig[op]["result"] for node in nodes),
                "examples", "Supply an explicit typed adapter between the result sorts.")
        if all(node[0] == op for node in nodes):
            return [op, *(visit(list(cs)) for cs in zip(*(n[1:] for n in nodes), strict=True))]
        col = key(nodes)
        if col not in columns:
            require(len(columns) < 32, "arguments", "Split the method at a shared prerequisite.")
            columns[col] = len(columns)
            bindings.append(nodes)
        return {"variable": columns[col], "sort": sig[op]["result"]}

    pattern = [visit(list(parts)) for parts in zip(*rows, strict=True)]
    for i, row in enumerate(rows):
        env = {j: values[i] for j, values in enumerate(bindings)}
        require([fill(term, env) for term in pattern] == row,
                f"examples[{i}]", "Recover the exact input including repeated positions.")
    return pattern, bindings


def probe(sig, pattern, training, inputs, row, i, previous):
    items = example(row, sig, f"probes[{i}]")
    env = {}
    missing = []
    issue = None
    if len(pattern) != len(items):
        issue = "port-count"
    else:
        for pos, (term, value) in enumerate(zip(pattern, items, strict=True)):
            if not match(sig, term, value, env):
                issue = "goal" if pos == 0 else f"port[{pos - 1}]"
                break
    for k, v in row["profile"].items():
        if any(r["profile"][k] != v for r in training):
            missing.append(k)
    return dict(reference=row["reference"], matches=issue is None, mismatch=issue,
                context_changes=sorted(missing), repeats_input=items in inputs,
                repeats_goal=any(row["goal"] == ex["goal"] for ex in training),
                repeats_probe=key(items) in previous,
                bindings=[] if issue else [dict(variable=k, value=v) for k, v in sorted(env.items())])


def propose(document, provider):
    exact(document, "schema provider signature examples probes", "abstraction")
    require(document["schema"] == SCHEMA and document["provider"] == provider,
            "abstraction.provider", "Pin the current released vocabulary and schema.")
    sig = signature(document["signature"])
    training = array(document["examples"], 32, "examples")
    probes = array(document["probes"], 32, "probes")
    require(len(training) >= 2, "examples", "Compare two or more separately specified applications.")
    inputs = [example(row, sig, f"examples[{i}]") for i, row in enumerate(training)]
    require(len(set(map(len, inputs))) == 1, "ports", "Align the number and order of obligations first.")
    pattern, bindings = common(sig, inputs)
    variables = {}
    for i, term in enumerate(pattern):
        parse(sig, term, f"pattern[{i}]", variables=variables)
    changes = sorted(field for field in training[0]["profile"]
                     if len({row["profile"][field] for row in training}) > 1)
    previous, tests = set(), []
    for i, row in enumerate(probes):
        tests.append(probe(sig, pattern, training, inputs, row, i, previous))
        previous.add(key([row["goal"], *row["ports"]]))
    refs = [row["reference"] for row in [*training, *probes]]
    require(len(set(refs)) == len(refs), "reference", "Separate the examples from their challenges.")
    sizes = dict(inputs=sum(len(flat(x)) for row in inputs for x in row),
                 pattern=sum(len(flat(x)) for x in pattern),
                 bindings=sum(len(flat(x)) for col in bindings for x in col))
    # Only variables constrained by the goal can be inferred by a request on its own.
    known = {x["variable"] for x in flat(pattern[0]) if type(x) is dict}
    residual = sorted(variables.keys() - known)
    issue = ("context-adapter" if changes else "whole-goal-variable" if type(pattern[0]) is dict
             else "constant-goal" if not known else "extra-bindings" if residual else "requires-proof")
    methods = dict(conclusion=pattern[0], ports=pattern[1:])
    return dict(schema=SCHEMA, provider=provider, source=key(document), state="proposal",
                reason=issue, pattern=methods, missing_arguments=residual, context_changes=changes,
                recovery=[dict(reference=row["reference"], arguments=[
                    dict(variable=j, value=values[i]) for j, values in enumerate(bindings)])
                    for i, row in enumerate(training)],
                probes=tests, symbols=sizes, scope="Typed pattern recovery only. Prove the general law, "
                "any change of profile and each receiving use. A matching probe is not a theorem. "
                "Repeat flags compare training inputs, training goals and earlier probe inputs "
                "by syntax, regardless of profile.")
