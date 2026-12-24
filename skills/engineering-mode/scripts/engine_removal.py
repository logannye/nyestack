"""Check a matched hold, removal and unrelated control on one approved formal history."""

from engine_io import exact, key, natural, pin, require
from engine_score import boolean, bounded, distinct, matched, pins, tupled
from work_shape import array, number, sequence


def closure(roots, edges):
    reached = set(roots)
    trail = []
    while True:
        old = len(reached)
        for parent, child in edges:
            if parent in reached and child not in reached:
                trail.append((parent, child))
                reached.add(child)
        if len(reached) == old:
            return reached, trail


def cuts(obs, design, target):
    nodes = bounded(design["nodes"], 64, "nodes")
    for x in nodes:
        pin(x, "nodes")
    distinct(nodes, "nodes")
    require(target in nodes, "nodes", "Enroll the original terminal in the checkpoint graph.")
    mode = design["mode"]
    require(mode in ("proof", "discovery"), "mode", "Declare a logical or a discovery intervention.")
    edges = []
    for field in ("proof", "discovery"):
        for j, pair in enumerate(array(design[field], 96, field)):
            loc = f"{field}[{j}]"
            a, b = matched(pair, 2, loc)
            require(a in nodes and b in nodes, loc, "Restore both endpoints in the checkpoint inventory.")
            if field == "proof" or mode == "discovery":
                edges.append((a, b))
    for field in ("drop", "control"):
        seeds = bounded(design[field], 32, field)
        require(all(x in nodes for x in seeds), field, "Use only declared version identities for removals.")
        distinct(seeds, field)
    require(set(design["drop"]).isdisjoint(design["control"]), "control",
            "Choose a separate control that preserves the selected path.")
    def arrows(pairs):
        return sequence("(" + obs.atom(a) + "," + obs.atom(b) + ")" for a, b in pairs)
    graph = obs.issue("graph", "List Erasure.Edge", arrows(edges))
    output = {}
    for name in ("hold", "drop", "control"):
        roots = [] if name == "hold" else design[name]
        affected, trail = closure(roots, edges)
        kept = [v for v in nodes if v not in affected]
        omitted = [v for v in nodes if v in affected]
        output[name] = kept, omitted
        start = sequence(map(obs.atom, roots))
        cert = obs.issue(name + "Cut", "Intervention.Cut", tupled(start, graph, arrows(trail)))
        obs.lines.append(f"theorem {name}Correct (v : Nat) : v ∈ Intervention.affected {cert} ↔"
                         f" Erasure.Affected {cert}.roots {cert}.edges v :="
                         f" Erasure.correct {cert}.roots {cert}.edges {cert}.trail rfl v")
        for v in nodes:
            obs.lines.append(f"example : Erasure.has {obs.atom(v)} (Intervention.affected {cert}) ="
                             f" {boolean(v in affected)} := rfl")
    require(target in output["control"][0] and set(output["drop"][1]).isdisjoint(output["control"][1]),
            "control", "Use a control whose full closure leaves the terminal and selected closure intact.")
    return output


def removal(obs, plan, logs):
    exact(plan, "version slot checkpoint sunk nodes proof discovery mode drop control", "policy.design")
    pins(plan, "version checkpoint", "policy.design")
    task = plan["slot"]
    goal = obs.slot(task, "slot")
    natural(plan["sunk"], "sunk")
    graph = cuts(obs, plan, task["target"])
    exact(logs, "hold drop control", "records")
    terms, branches = [], {}
    for label in ("hold", "drop", "control"):
        data = logs[label]
        exact(data, "checkpoint retained remapped scan packet total row earlier regenerated", label)
        kept, dropped = graph[label]
        require(data["checkpoint"] == plan["checkpoint"], label + ".checkpoint",
                "Restart all three branches at the independently selected history.")
        require(data["retained"] == kept, label + ".retained",
                "Retain the exact ordered complement of the declared cut at the common checkpoint.")
        name, v = obs.response(task, plan["version"], data["row"], label + ".row")
        for j, token in enumerate(matched(data["remapped"], len(kept), label + ".remapped")):
            expected = key(["nyestack.retained/1", data["checkpoint"], label, data["row"]["session"], kept[j]])
            require(token == expected and token not in plan["nodes"], f"{label}.remapped[{j}]",
                    "Rebind this survivor to the checkpoint, branch and fresh observed session in roster order.")
        distinct(data["remapped"], label + ".remapped")
        for field in ("scan", "packet", "total"):
            natural(data[field], label + "." + field)
        for field in ("earlier", "regenerated"):
            visible = array(data[field], 64, label + "." + field)
            require(all(k in dropped for k in visible), label + "." + field,
                    "Bind each recovered or surviving claim to an actual removed identity.")
            distinct(visible, label + "." + field)
        price = plan["sunk"] + data["scan"] + data["packet"] + v["paid"]
        require(price == data["total"], label + ".total", "Include the prefix, scan, restart traffic and new work.")
        if price > task["budget"]:
            obs.failures.append(label + " combined charges exceed the original budget")
        terms.append(tupled(name, number(data["scan"]), number(data["packet"]), number(price)))
        branches[label] = dict(**v, total=price, removed=dropped)
    h, d, c = [branches[k] for k in ("hold", "drop", "control")]
    earlier = bool(logs["drop"]["earlier"])
    path = task["target"] in d["removed"]
    regenerated = bool(logs["drop"]["regenerated"]) or (
        path and any(s["answer"] is not None for s in logs["drop"]["row"]["steps"]))
    credited = (not obs.failures and path and h["solved"] and not d["solved"] and c["solved"]
                and d["attempted"] and not (earlier or regenerated or d["recovered"]))
    obs.issue("trial", "Intervention.Trial", tupled(goal, number(plan["sunk"]), "dropCut", *terms,
                                                   boolean(earlier), boolean(regenerated)))
    obs.lines.append(f"example : Intervention.eligible trial = {boolean(not obs.failures)} := rfl")
    obs.lines.append(f"theorem decision : Intervention.credit trial = {boolean(credited)} := rfl")
    if credited:
        obs.lines.append("theorem implication : Erasure.Affected trial.split.roots trial.split.edges"
                         " trial.slot.target ∧ Intervention.answered trial.drop = false :="
                         " ⟨Intervention.reached trial decision,(Intervention.specific trial decision).2.1⟩")
    else:
        obs.lines.append("theorem implication : Intervention.credit trial ≠ true :="
                         " fun h => Bool.false_ne_true (decision.symm.trans h)")
    status = "ineligible" if obs.failures else "bounded-loss" if credited else "no-credit"
    return dict(status=status, branches=branches, reached=path, earlier=earlier, regenerated=regenerated,
                cost_difference=d["total"] - h["total"])
