"""Exact finite models for local updates, reductions and collective observables."""

from collections import namedtuple

from science import array, fields, integer


Population = namedtuple("Population", "n inputs rules schedule")


class Kernel(namedtuple("Kernel", "rows scale labels rewards")):
    @property
    def size(self):
        return len(self.rows)


def population(system):
    fields(system, "system", "version", "kind", "inputs", "rules", "schedule")
    integer(system["version"], "system.version", 1, 1)
    if system["kind"] != "agents":
        raise ValueError('system.kind: supply "agents" with binary local rules')
    inputs = array(system["inputs"], "system.inputs", 1, 8)
    n = len(inputs)
    rules = array(system["rules"], "system.rules", n, n)
    for i, (row, rule) in enumerate(zip(inputs, rules)):
        path = f"system.inputs[{i}]"
        for j, site in enumerate(array(row, path, 0, n)):
            integer(site, f"{path}[{j}]", 0, n - 1)
        if len(set(row)) != len(row):
            raise ValueError(f"{path}: list each input site at most once, in truth table order")
        width = 1 << len(row)
        if not isinstance(rule, str) or len(rule) != width or set(rule) - set("01"):
            raise ValueError(f"system.rules[{i}]: give {width} binary digits in input order from all zeros to all ones")
    schedule = system["schedule"]
    if schedule not in ("parallel", "random"):
        if not isinstance(schedule, list):
            raise ValueError('system.schedule: choose "parallel", "random" or a permutation of site indices')
        for j, site in enumerate(array(schedule, "system.schedule", n, n)):
            integer(site, f"system.schedule[{j}]", 0, n - 1)
        if len(set(schedule)) != n:
            raise ValueError("system.schedule: a serial sweep visits each site exactly once")
    return Population(n, inputs, rules, schedule)


def input_index(model, state, site):
    key = 0
    for i in model.inputs[site]:
        key = 2 * key + ((state >> (model.n - 1 - i)) & 1)
    return key


def read_rule(model, state, site):
    return int(model.rules[site][input_index(model, state, site)])


def replace_site(model, state, site):
    shift = model.n - 1 - site
    return (state & ~(1 << shift)) | (read_rule(model, state, site) << shift)


def step(model, state, selected=None, reads=None):
    def record(x, i):
        if reads is not None:
            reads.append({"site": i, "inputs": model.inputs[i], "index": input_index(model, x, i),
                          "write": read_rule(model, x, i)})

    if model.schedule == "parallel":
        for i in range(model.n):
            record(state, i)
        return sum(read_rule(model, state, i) << (model.n - 1 - i) for i in range(model.n))
    if model.schedule == "random":
        record(state, selected)
        return replace_site(model, state, selected)
    for site in model.schedule:
        record(state, site)
        state = replace_site(model, state, site)
    return state


def successors(model, state):
    weights = [0] * (1 << model.n)
    choices = range(model.n) if model.schedule == "random" else [None]
    for site in choices:
        weights[step(model, state, site)] += 1
    return weights


def kernel(system):
    if not isinstance(system, dict) or system.get("kind") not in ("agents", "chain"):
        raise ValueError('system.kind: choose "agents" or "chain" for a finite probability kernel')
    if system["kind"] == "agents":
        model = population(system)
        rows = [{0: successors(model, s)} for s in range(1 << model.n)]
        scale = model.n if model.schedule == "random" else 1
        return Kernel(rows, scale, [0] * len(rows), [{0: 0} for _ in rows])
    fields(system, "system", "version", "kind", "scale", "labels", "rows")
    integer(system["version"], "system.version", 1, 1)
    scale = integer(system["scale"], "system.scale", 1, 10**6)
    size = len(array(system["rows"], "system.rows", 1, 256))
    labels = array(system["labels"], "system.labels", size, size)
    for i, label in enumerate(labels):
        integer(label, f"system.labels[{i}]", 0, 10**6)
    rows, rewards = [], []
    entries = 0
    for i, actions in enumerate(system["rows"]):
        path = f"system.rows[{i}]"
        by_action, gains = {}, {}
        for j, item in enumerate(array(actions, path, 1, 8)):
            at = f"{path}[{j}]"
            fields(item, at, "action", "weights", "reward")
            action = integer(item["action"], at + ".action", 0, 7)
            if action in by_action:
                raise ValueError(f"{at}.action: give one distribution per enabled action")
            entries += size
            if entries > 131072:
                raise ValueError(f"{at}.weights: limit the full chain to 131072 weight entries")
            weights = array(item["weights"], at + ".weights", size, size)
            for k, w in enumerate(weights):
                integer(w, f"{at}.weights[{k}]", 0, scale)
            if sum(weights) != scale:
                raise ValueError(f"{at}.weights: supply weights summing to system.scale ({scale})")
            by_action[action] = weights
            gains[action] = integer(item["reward"], at + ".reward", -(10**6), 10**6)
        rows.append(by_action)
        rewards.append(gains)
    return Kernel(rows, scale, labels, rewards)
