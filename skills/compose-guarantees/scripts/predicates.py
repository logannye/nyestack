"""Check complete, duplicate-key-free JSON values against a trusted composition rule.

Names and units are case-sensitive ASCII tokens of 1–96 characters. Up to 4,096
services with 65,536 edges, or 256 phases with 4,096 allocations each and 65,536
in total. Quantities are integers in [0, 2**63 - 1]. Sums use exact arithmetic.
"""

from graphlib import CycleError, TopologicalSorter
import re


TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")
MAX_NAMES = 4096
MAX_PHASES = 256
MAX_ENTRIES = 65536
MAX_VALUE = 2**63 - 1


def _token(value, path):
    if type(value) is not str or not TOKEN.fullmatch(value):
        raise ValueError(f"{path}: use a name or unit matching {TOKEN.pattern}")


def _fields(value, expected, path):
    if type(value) is not dict:
        raise ValueError(f"{path}: supply an object")
    for key in expected:
        if key not in value:
            raise ValueError(f"{path}: supply missing field '{key}'")
    if len(value) != len(expected):
        allowed = set(expected)
        for key in value:
            if key not in allowed:
                _token(key, f"{path} key")
                raise ValueError(f"{path}: remove unexpected field '{key}'")


def _names(values, path, minimum=1):
    if type(values) is not list or not minimum <= len(values) <= MAX_NAMES:
        raise ValueError(f"{path}: supply a list of {minimum} to {MAX_NAMES} distinct names")
    seen = set()
    for i, name in enumerate(values):
        _token(name, f"{path}[{i}]")
        if name in seen:
            raise ValueError(f"{path}[{i}]: remove duplicate '{name}'")
        seen.add(name)
    return seen


def _quantity(value, path):
    if type(value) is not int or not 0 <= value <= MAX_VALUE:
        raise ValueError(f"{path}: supply an integer between 0 and {MAX_VALUE}")
    return value


def _bounds(value, path):
    low = _quantity(value["min"], f"{path}.min")
    high = _quantity(value["max"], f"{path}.max")
    if low > high:
        raise ValueError(f"{path}: min {low} exceeds max {high}, supply a nonempty interval")
    return [low, high]


def validate(rule):
    """Reject an unsupported or incomplete trusted requirement before consulting observations."""
    if type(rule) is not dict or rule.get("kind") not in ("startup", "interval", "budget"):
        raise ValueError("rule.kind: choose startup, interval or budget")
    if rule["kind"] == "startup":
        _fields(rule, ("kind", "services"), "rule")
        _names(rule["services"], "rule.services")
    elif rule["kind"] == "interval":
        _fields(rule, ("kind", "unit", "min", "max"), "rule")
        _token(rule["unit"], "rule.unit")
        _bounds(rule, "rule")
    else:
        _fields(rule, ("kind", "unit", "limit", "phases"), "rule")
        _token(rule["unit"], "rule.unit")
        _quantity(rule["limit"], "rule.limit")
        phases = rule["phases"]
        if type(phases) is not dict or not 1 <= len(phases) <= MAX_PHASES:
            raise ValueError(f"rule.phases: declare an object with 1 to {MAX_PHASES} phases")
        entries = 0
        for phase, names in phases.items():
            _token(phase, "rule.phases key")
            entries += len(_names(names, f"rule.phases.{phase}"))
            if entries > MAX_ENTRIES:
                raise ValueError(f"rule.phases: at most {MAX_ENTRIES} allocations across all phases")


def _startup(services, facts):
    """Rank all services from a cold start, or exhibit a cycle in 'needs' direction.

    Every prerequisite must become ready first and stay ready. No fallback is
    available. Progress also requires eventual local response once enabled.
    """
    _fields(facts, ("needs",), "facts")
    needs = facts["needs"]
    _fields(needs, services, "facts.needs")
    graph = {}
    edges = 0
    for name in sorted(services):
        path = f"facts.needs.{name}"
        deps = _names(needs[name], path, minimum=0)
        edges += len(deps)
        if edges > MAX_ENTRIES:
            raise ValueError(f"{path}: at most {MAX_ENTRIES} edges across all services")
        graph[name] = sorted(deps)
        for dep in graph[name]:
            if dep not in needs:
                raise ValueError(f"{path}: reconcile unknown prerequisite '{dep}' with rule.services")

    rank = {}
    try:
        for name in TopologicalSorter(graph).static_order():
            rank[name] = 1 + max((rank[dep] for dep in graph[name]), default=-1)
    except CycleError as exc:
        cycle = " -> ".join(reversed(exc.args[1]))
        raise ValueError(f"facts.needs: blocked startup cycle {cycle}. Break a required dependency.") from exc
    return {"rank": rank}


def _budget(rule, facts):
    phases = facts["phases"]
    _fields(phases, rule["phases"], "facts.phases")
    limit = rule["limit"]
    unit = rule["unit"]
    totals = {}
    for phase in sorted(rule["phases"]):
        path = f"facts.phases.{phase}"
        allocations = phases[phase]
        names = rule["phases"][phase]
        _fields(allocations, names, path)
        total = sum(_quantity(allocations[name], f"{path}.{name}") for name in names)
        if total > limit:
            raise ValueError(f"{path}: {total} {unit} exceeds limit {limit} {unit}. "
                             f"Reduce concurrent allocations by at least {total - limit} {unit}.")
        totals[phase] = total
    return {"totals": totals, "unit": unit, "limit": limit}


def evaluate(rule, facts):
    """Return a witness for the supplied facts, raising ValueError on violation or missing evidence."""
    validate(rule)
    if rule["kind"] == "startup":
        return _startup(rule["services"], facts)
    budget = rule["kind"] == "budget"
    _fields(facts, ("unit", "phases") if budget else ("unit", "min", "max"), "facts")
    unit = rule["unit"]
    if facts["unit"] != unit:
        raise ValueError(f"facts.unit: supply observations in exactly '{unit}'")
    if budget:
        return _budget(rule, facts)

    producer = _bounds(facts, "facts")
    consumer = [rule["min"], rule["max"]]
    if producer[0] < consumer[0] or producer[1] > consumer[1]:
        raise ValueError(f"facts: producer {producer} {unit} outside consumer {consumer} {unit}. "
                         "Keep both endpoints inside the inclusive consumer interval.")
    return {"producer": producer, "consumer": consumer, "unit": unit}


def observation_key(key, where):
    _fields(key, ("subject_sha256", "inputs_sha256", "window", "metric", "unit"), where)
    for field in ("subject_sha256", "inputs_sha256"):
        if type(key[field]) is not str or not re.fullmatch("[0-9a-f]{64}", key[field]):
            raise ValueError(f"{where}.{field}: bind the exact subject and input hashes")
    for field in ("unit", "metric"):
        _token(key[field], where + "." + field)
    window = key["window"]
    _fields(window, ("start", "end"), where + ".window")
    if _quantity(window["start"], where + ".start") >= _quantity(window["end"], where + ".end"):
        raise ValueError(f"{where}.window: provide a nonempty half-open interval in UTC seconds")


def scale(key, unit, relation):
    if relation in ("equal", "subset") and key["unit"] == unit:
        return 1
    if relation == "ms-to-us" and (key["unit"], unit) == ("ms", "us"):
        return 1000
    raise ValueError("NYE-LINK-01: use identical units or the registered exact ms-to-us translation")


def bind(rule, key, provider_key, bounds, relation, copy=None):
    """Interpret the consumer requirement over the actual validated provider endpoints."""
    observation_key(key, "need")
    observation_key(provider_key, "observation")
    if provider_key != key:
        raise ValueError("NYE-LINK-01: subject, inputs, window, metric or unit differ. Remeasure this scope.")
    validate(rule)
    if rule["kind"] != "interval" or type(bounds) is not list or len(bounds) != 2:
        raise ValueError("NYE-LINK-01: provide both provider endpoints and the consumer interval")
    _bounds({"min": bounds[0], "max": bounds[1]}, "provider")
    multiplier = scale(key, rule["unit"], relation)
    validated = evaluate(rule, {"unit": rule["unit"], "min": bounds[0] * multiplier,
                                "max": bounds[1] * multiplier})
    if copy is not None:
        repeated = evaluate(rule, copy)["producer"]
        if relation == "subset":
            compatible = repeated[0] <= validated["producer"][0] and validated["producer"][1] <= repeated[1]
        else:
            compatible = repeated == validated["producer"]
        if not compatible:
            raise ValueError("NYE-LINK-01: the copy loses provider values. Use the direct observation reference.")
    return {**validated, "relation": relation, "scale": multiplier, "key": {**key, "unit": rule["unit"]}}
